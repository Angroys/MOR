//! Remembers which apps are in full screen and restores them when they open.
//!
//! Everything runs on the main thread, in response to a notification or a one-shot timer.
//! There are no repeating timers. Each function that is called from outside borrows the agent
//! once; none of them calls another.

use std::cell::RefCell;
use std::collections::HashMap;
use std::ptr::NonNull;
use std::sync::OnceLock;
use std::time::{Duration, Instant};

use block2::RcBlock;
use dispatch2::{DispatchQueue, DispatchTime};
use objc2::rc::Retained;
use objc2::runtime::{NSObjectProtocol, ProtocolObject};
use objc2_app_kit::{
    NSApplicationActivationPolicy, NSRunningApplication, NSWorkspace,
    NSWorkspaceActiveSpaceDidChangeNotification, NSWorkspaceApplicationKey,
    NSWorkspaceDidActivateApplicationNotification, NSWorkspaceDidLaunchApplicationNotification,
    NSWorkspaceDidTerminateApplicationNotification,
};
use objc2_foundation::{
    NSNotification, NSNotificationCenter, NSNotificationName, NSOperationQueue,
};

use crate::ax::{self, Element};
use crate::policy::{
    READ_BACK_DELAY, RESTORE_WINDOW, RecordAction, RestoreAction, RestorePolicy, WindowState,
    record_action, should_query_space_change, startup_record_action,
};
use crate::settings::Settings;
use crate::spaces::{self, SpaceEvent, SpaceEvents};
use crate::{dry_run, log};

type App = Retained<NSRunningApplication>;

/// When to look at an app again whose windows did not answer after a Space change.
const SERIES: [f64; 4] = [0.15, 0.35, 0.6, 1.0];
/// When to look at a launched app, in case it sends no window events.
const LAUNCH_CHECKS: [f64; 6] = [0.3, 1.0, 2.0, 4.0, 7.0, 11.0];

/// An app that was launched and should go to full screen.
struct Restore {
    /// Identifies this launch in timers and window events.
    id: u64,
    app: App,
    element: Element,
    observer: Option<ax::Observer>,
    windows: Vec<Element>,
    policy: RestorePolicy,
    /// The window that was last written, until the result is read.
    target: Option<Element>,
    settling: Option<u64>,
    read_back: Option<u64>,
}

/// An app that is looked at a few more times after a Space change.
struct Series {
    id: u64,
    app: App,
}

/// The app in a full-screen Space, if it is known.
struct Space {
    app: Option<App>,
    owner: Option<Owner>,
}

type Owner = (i32, String);

#[derive(Default)]
struct Agent {
    settings: Settings,
    trusted: bool,
    running: bool,
    restores: HashMap<i32, Restore>,
    series: HashMap<i32, Series>,
    spaces: HashMap<u64, Space>,
    /// Apps that could not be restored. Their window does not mean that the user left full screen.
    protected: HashMap<i32, App>,
    /// The app in front at the last Space change, for the public notification.
    previous: i32,
    last_id: u64,
    space_events: Option<SpaceEvents>,
    observers: Vec<Observer>,
    activation: Option<Observer>,
    termination: Option<Observer>,
}

thread_local! {
    static AGENT: RefCell<Agent> = RefCell::default();
}

fn with<R>(work: impl FnOnce(&mut Agent) -> R) -> R {
    AGENT.with_borrow_mut(work)
}

fn now() -> f64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_secs_f64()
}

/// Runs `work` once on the main queue.
pub fn after(seconds: f64, work: impl FnOnce() + Send + 'static) {
    let delay = Duration::try_from_secs_f64(seconds).unwrap_or_default();
    if let Ok(when) = DispatchTime::try_from(delay) {
        let _ = DispatchQueue::main().after(when, work);
    }
}

pub fn frontmost() -> Option<App> {
    NSWorkspace::sharedWorkspace().frontmostApplication()
}

pub fn frontmost_pid() -> i32 {
    frontmost().map_or(0, |app| app.processIdentifier())
}

pub fn bundle_of(app: &NSRunningApplication) -> Option<String> {
    app.bundleIdentifier()
        .map(|bundle| bundle.to_string())
        .filter(|bundle| !bundle.is_empty())
}

pub fn name_of(app: &NSRunningApplication) -> String {
    app.localizedName()
        .map(|name| name.to_string())
        .or_else(|| bundle_of(app))
        .unwrap_or_default()
}

/// The bundle identifier of an app that may be remembered and restored.
fn eligible(settings: &Settings, app: &NSRunningApplication) -> Option<String> {
    let regular = app.activationPolicy() == NSApplicationActivationPolicy::Regular;
    bundle_of(app)
        .filter(|bundle| regular && !app.isTerminated() && !settings.ignored.contains_key(bundle))
}

// Called by the app and by the notifications.

pub fn settings() -> Settings {
    with(|agent| agent.settings.clone())
}

/// Starts, stops or changes the agent. `trusted` is the Accessibility permission.
pub fn configure(settings: Settings, trusted: bool) {
    with(|agent| {
        agent.settings = settings;
        agent.trusted = trusted;
        agent.update();
    });
}

/// Changes and saves the settings.
pub fn change_settings(change: impl FnOnce(&mut Settings)) {
    with(|agent| {
        change(&mut agent.settings);
        agent.save();
        agent.update();
    });
}

pub fn space_event(event: SpaceEvent, frontmost: i32) {
    let app = NSRunningApplication::runningApplicationWithProcessIdentifier(frontmost);
    log(|| {
        format!(
            "{event:?}, in front: {}",
            app.as_deref().map(name_of).unwrap_or_default()
        )
    });
    with(|agent| match event {
        SpaceEvent::Created(space) => agent.space_created(space, app),
        SpaceEvent::Destroyed(space) => agent.space_destroyed(space, app),
    });
}

/// The windows of the app in restore session `id` changed.
pub fn windows_changed(id: u64) {
    with(|agent| {
        let Some(pid) = agent.restore_pid(id) else {
            return;
        };
        if let Some(restore) = agent.restores.get_mut(&pid) {
            restore.watch_windows();
        }
        agent.restore_changed(pid, false);
        agent.attempt(pid);
    });
}

fn launched(app: App) {
    log(|| format!("launched: {}", name_of(&app)));
    with(|agent| agent.start_restore(app));
}

fn terminated(app: &NSRunningApplication) {
    with(|agent| {
        let pid = app.processIdentifier();
        agent.series.remove(&pid);
        agent.protected.remove(&pid);
        if agent.restores.contains_key(&pid) {
            agent.finish(pid, false);
        }
        agent.update_observers();
    });
}

fn active_space_changed() {
    with(|agent| {
        let Some(app) = frontmost() else { return };
        let pid = app.processIdentifier();
        let saved = agent.settings.state(&bundle_of(&app).unwrap_or_default());
        let previous = std::mem::replace(&mut agent.previous, pid);
        if should_query_space_change(previous, pid, saved) {
            agent.record_space(app, previous == pid);
        }
    });
}

impl Agent {
    fn next_id(&mut self) -> u64 {
        self.last_id += 1;
        self.last_id
    }

    fn save(&self) {
        if !dry_run() {
            self.settings.save();
        }
    }

    /// Makes the running parts match the settings and the permission.
    fn update(&mut self) {
        // A dry run watches Spaces and launches, but never uses Accessibility.
        if !self.settings.reopen || !(self.trusted || dry_run()) {
            self.stop();
            return;
        }
        if !self.running {
            self.start();
        }
        let settings = &self.settings;
        let remembered = |app: &NSRunningApplication| {
            bundle_of(app).is_some_and(|bundle| settings.state(&bundle) == WindowState::Fullscreen)
        };
        self.series
            .retain(|_, series| eligible(settings, &series.app).is_some());
        self.protected.retain(|_, app| remembered(app));
        self.restores.retain(|_, restore| remembered(&restore.app));
        self.update_observers();
    }

    fn start(&mut self) {
        self.running = true;
        self.previous = frontmost_pid();
        // SAFETY: constants exported by AppKit.
        let (did_launch, space_changed) = unsafe {
            (
                NSWorkspaceDidLaunchApplicationNotification,
                NSWorkspaceActiveSpaceDidChangeNotification,
            )
        };
        self.observers.push(Observer::for_app(did_launch, launched));
        self.space_events = SpaceEvents::start();
        if self.space_events.is_some() {
            self.find_existing_spaces();
        } else {
            log(|| "using the public Space notification".into());
            self.observers
                .push(Observer::new(space_changed, |_| active_space_changed()));
        }
        if !self.trusted {
            return;
        }
        ax::limit_waiting();
        for app in &NSWorkspace::sharedWorkspace().runningApplications() {
            self.record(&app, true);
        }
    }

    fn stop(&mut self) {
        let settings = std::mem::take(&mut self.settings);
        // Dropping the old state removes its observers.
        *self = Self {
            settings,
            trusted: self.trusted,
            last_id: self.last_id,
            ..Self::default()
        };
    }

    /// App switches and exits only matter while something waits for them.
    fn update_observers(&mut self) {
        // SAFETY: constants exported by AppKit.
        let (did_activate, did_terminate) = unsafe {
            (
                NSWorkspaceDidActivateApplicationNotification,
                NSWorkspaceDidTerminateApplicationNotification,
            )
        };
        if self.restores.is_empty() {
            self.activation = None;
        } else if self.activation.is_none() {
            self.activation = Some(Observer::for_app(did_activate, |app| {
                with(|agent| agent.attempt(app.processIdentifier()));
            }));
        }
        if self.restores.is_empty() && self.series.is_empty() {
            self.termination = None;
        } else if self.termination.is_none() {
            self.termination = Some(Observer::for_app(did_terminate, |app| terminated(&app)));
        }
    }

    // Recording

    fn remember(&mut self, app: &NSRunningApplication, state: WindowState) {
        let Some(bundle) = eligible(&self.settings, app) else {
            return;
        };
        if self.settings.state(&bundle) == state {
            return;
        }
        log(|| format!("{bundle} is now {state:?}"));
        if state == WindowState::Fullscreen {
            self.settings.remembered.insert(bundle, name_of(app));
        } else {
            self.settings.remembered.remove(&bundle);
        }
        self.save();
    }

    /// Looks at an app's windows and remembers or forgets it.
    fn record(&mut self, app: &NSRunningApplication, startup: bool) -> WindowState {
        let pid = app.processIdentifier();
        if !self.trusted || self.restores.contains_key(&pid) {
            return WindowState::Unknown;
        }
        let Some(bundle) = eligible(&self.settings, app) else {
            return WindowState::Unknown;
        };
        let observed = ax::application_state(pid);
        // An app that is quitting has no windows left, which says nothing.
        if app.isTerminated() {
            self.protected.remove(&pid);
            return WindowState::Unknown;
        }
        if observed == WindowState::Fullscreen {
            self.protected.remove(&pid);
        }
        let saved = self.settings.state(&bundle);
        let action = if startup {
            startup_record_action(saved, observed)
        } else {
            record_action(saved, observed, false, self.protected.contains_key(&pid))
        };
        if action != RecordAction::Nothing {
            self.remember(app, observed);
        }
        observed
    }

    /// Records an app after a Space change, and looks again if its windows do not answer yet.
    fn record_space(&mut self, app: App, repeat: bool) {
        let pid = app.processIdentifier();
        self.series.remove(&pid);
        let state = self.record(&app, false);
        if repeat
            && state == WindowState::Unknown
            && self.trusted
            && eligible(&self.settings, &app).is_some()
        {
            let id = self.next_id();
            self.series.insert(pid, Series { id, app });
            for delay in SERIES {
                after(delay, move || {
                    with(|agent| agent.continue_series(pid, id, delay))
                });
            }
        }
        self.update_observers();
    }

    fn continue_series(&mut self, pid: i32, id: u64, delay: f64) {
        let Some(series) = self.series.get(&pid).filter(|series| series.id == id) else {
            return;
        };
        let app = series.app.clone();
        let last = SERIES.last() == Some(&delay);
        if self.record(&app, false) != WindowState::Unknown || app.isTerminated() || last {
            self.series.remove(&pid);
            self.update_observers();
        }
    }

    // Full-screen Spaces

    fn find_existing_spaces(&mut self) {
        for space in spaces::existing(frontmost_pid()) {
            let app = space
                .owner
                .and_then(NSRunningApplication::runningApplicationWithProcessIdentifier);
            log(|| {
                let name = app.as_deref().map(name_of);
                format!(
                    "full-screen Space {} of {}",
                    space.id,
                    name.as_deref().unwrap_or("?")
                )
            });
            let owner = app.as_deref().and_then(owner);
            self.spaces.entry(space.id).or_insert(Space { app, owner });
        }
    }

    fn space_created(&mut self, space: u64, app: Option<App>) {
        let Some(app) = app else { return };
        if !self.trusted || eligible(&self.settings, &app).is_none() {
            return;
        }
        let pid = app.processIdentifier();
        self.spaces.insert(
            space,
            Space {
                owner: owner(&app),
                app: Some(app.clone()),
            },
        );
        self.series.remove(&pid);
        if self.restores.contains_key(&pid) {
            self.restore_changed(pid, false);
        } else {
            self.protected.remove(&pid);
            self.remember(&app, WindowState::Fullscreen);
        }
        self.update_observers();
    }

    fn space_destroyed(&mut self, space: u64, frontmost: Option<App>) {
        let Some(Space { app, owner }) = self.spaces.remove(&space) else {
            return;
        };
        if let Some((pid, _)) = &owner {
            self.restore_changed(*pid, true);
        }
        if still_fullscreen(&owner, self.spaces.values().map(|space| &space.owner)) {
            return;
        }
        if let Some(app) = app.or(frontmost) {
            self.record_space(app, true);
        }
    }

    // Restoring

    fn restore_pid(&self, id: u64) -> Option<i32> {
        self.restores
            .iter()
            .find(|(_, restore)| restore.id == id)
            .map(|(pid, _)| *pid)
    }

    fn start_restore(&mut self, app: App) {
        if !self.trusted {
            return;
        }
        let Some(bundle) = eligible(&self.settings, &app) else {
            return;
        };
        let settle = self.settings.settles(&bundle);
        let policy = RestorePolicy::new(self.settings.state(&bundle), true, settle, now());
        let pid = app.processIdentifier();
        if self
            .restores
            .get(&pid)
            .is_some_and(|restore| restore.app.isTerminated())
        {
            self.finish(pid, false);
        }
        if !policy.pending || self.restores.contains_key(&pid) {
            return;
        }
        let id = self.next_id();
        let element = ax::application(pid);
        let observer = ax::Observer::new(pid, &element, id);
        let mut restore = Restore {
            id,
            app,
            element,
            observer,
            windows: Vec::new(),
            policy,
            target: None,
            settling: None,
            read_back: None,
        };
        restore.watch_windows();
        self.restores.insert(pid, restore);
        self.update_observers();
        for delay in LAUNCH_CHECKS {
            after(delay, move || {
                with(|agent| {
                    if agent.restore_pid(id).is_some() {
                        agent.attempt(pid);
                    }
                });
            });
        }
        after(RESTORE_WINDOW, move || {
            with(|agent| {
                if agent.restore_pid(id).is_some() {
                    agent.finish(pid, false);
                }
            });
        });
        self.attempt(pid);
    }

    fn finish(&mut self, pid: i32, restored: bool) {
        let Some(restore) = self.restores.remove(&pid) else {
            return;
        };
        if restore.app.isTerminated() {
            self.protected.remove(&pid);
        } else if !restored && eligible(&self.settings, &restore.app).is_some() {
            self.protected.insert(pid, restore.app.clone());
        }
        self.update_observers();
    }

    /// The app's windows changed, so the next write waits until they are stable.
    fn restore_changed(&mut self, pid: i32, fullscreen_destroyed: bool) {
        let id = self.next_id();
        let Some(restore) = self.restores.get_mut(&pid) else {
            return;
        };
        if !restore.policy.window_event(now(), fullscreen_destroyed) {
            return;
        }
        restore.read_back = None;
        restore.target = None;
        restore.settle(id);
        // The app replaced a window that was already in full screen. Next time, wait for the
        // real one from the start.
        if fullscreen_destroyed && restore.policy.attempts > 0 && !restore.app.isTerminated() {
            let app = restore.app.clone();
            let bundle = eligible(&self.settings, &app);
            if let Some(bundle) = bundle.filter(|bundle| !self.settings.settles(bundle)) {
                self.settings.settling.insert(bundle, name_of(&app));
                self.save();
            }
        }
    }

    /// Puts the app in full screen if it is ready for that.
    fn attempt(&mut self, pid: i32) {
        let id = self.next_id();
        let Some(restore) = self.restores.get_mut(&pid) else {
            return;
        };
        if !self.trusted || eligible(&self.settings, &restore.app).is_none() {
            self.finish(pid, false);
            return;
        }
        if restore.policy.waiting_for_window && now() < restore.policy.deadline {
            let standard = restore
                .window()
                .is_some_and(|window| ax::is_standard(&window));
            if restore.policy.standard_window(now(), standard) {
                restore.settle(id);
            }
        }
        let policy = &restore.policy;
        if restore.settling.is_some() || restore.read_back.is_some() || !policy.due(now()) {
            return;
        }
        let mut in_front = frontmost_pid() == pid;
        let mut state = WindowState::Unknown;
        let mut writable = false;
        let mut window = None;
        if in_front && now() < policy.deadline && policy.attempts_left() {
            window = restore.window();
            if let Some(window) = &window {
                state = ax::window_state(window).unwrap_or(WindowState::Unknown);
                writable = state == WindowState::Windowed && ax::can_set_fullscreen(window);
            }
            // The calls above can take a while. Never act on an app that is no longer in front.
            in_front = frontmost_pid() == pid;
        }
        if restore.app.isTerminated() {
            self.finish(pid, false);
            return;
        }
        match restore.policy.attempt(now(), in_front, state, writable) {
            RestoreAction::Complete => self.finish(pid, true),
            RestoreAction::GiveUp => self.finish(pid, false),
            RestoreAction::Write => {
                if let Some(window) = &window {
                    ax::set_fullscreen(window, true);
                }
                restore.target = window;
                restore.read_back = Some(id);
                after(READ_BACK_DELAY, move || {
                    with(|agent| agent.read_back(pid, id))
                });
            }
            RestoreAction::Wait | RestoreAction::Settle => {}
        }
    }

    /// Checks whether the last write worked.
    fn read_back(&mut self, pid: i32, id: u64) {
        let next = self.next_id();
        let Some(restore) = self.restores.get_mut(&pid) else {
            return;
        };
        if restore.read_back != Some(id) {
            return;
        }
        restore.read_back = None;
        let state = restore
            .target
            .take()
            .map_or(WindowState::Unknown, |window| ax::fullscreen(&window));
        if !self.trusted || eligible(&self.settings, &restore.app).is_none() {
            self.finish(pid, false);
            return;
        }
        match restore.policy.read_back(now(), state) {
            RestoreAction::Complete => self.finish(pid, true),
            RestoreAction::GiveUp => self.finish(pid, false),
            RestoreAction::Settle => restore.settle(next),
            RestoreAction::Wait | RestoreAction::Write => self.attempt(pid),
        }
    }

    fn settled(&mut self, pid: i32, id: u64) {
        let Some(restore) = self.restores.get_mut(&pid) else {
            return;
        };
        if restore.settling == Some(id) {
            restore.settling = None;
            self.attempt(pid);
        }
    }
}

impl Restore {
    fn watch_windows(&mut self) {
        let Some(observer) = &self.observer else {
            return;
        };
        let Some(windows) = ax::windows(&self.element) else {
            return;
        };
        for window in windows
            .iter()
            .filter(|window| !self.windows.contains(window))
        {
            observer.watch_window(window);
        }
        self.windows = windows;
    }

    fn window(&self) -> Option<Element> {
        if self.policy.attempts > 0 || self.policy.settling {
            ax::settled_window(&self.element)
        } else {
            ax::focused_window(&self.element)
        }
    }

    /// Tries again when the windows had time to settle. A newer call replaces a waiting one.
    fn settle(&mut self, id: u64) {
        self.settling = None;
        if self.policy.waiting_for_window {
            return;
        }
        self.settling = Some(id);
        let pid = self.app.processIdentifier();
        let delay = (self.policy.next_attempt - now()).max(0.0);
        after(delay, move || with(|agent| agent.settled(pid, id)));
    }
}

fn owner(app: &NSRunningApplication) -> Option<Owner> {
    Some((app.processIdentifier(), bundle_of(app)?))
}

/// The app of a closed Space still has another full-screen Space.
fn still_fullscreen<'a>(
    closed: &Option<Owner>,
    mut open: impl Iterator<Item = &'a Option<Owner>>,
) -> bool {
    closed.is_some() && open.any(|owner| owner == closed)
}

/// A workspace notification, observed until this is dropped.
struct Observer {
    center: Retained<NSNotificationCenter>,
    token: Retained<ProtocolObject<dyn NSObjectProtocol>>,
}

impl Observer {
    fn new(name: &NSNotificationName, handler: impl Fn(&NSNotification) + 'static) -> Self {
        let center = NSWorkspace::sharedWorkspace().notificationCenter();
        let block = RcBlock::new(move |notification: NonNull<NSNotification>| {
            // SAFETY: the notification center passes a valid notification.
            handler(unsafe { notification.as_ref() });
        });
        // SAFETY: the block takes one notification and always runs on the main queue.
        let token = unsafe {
            center.addObserverForName_object_queue_usingBlock(
                Some(name),
                None,
                Some(&NSOperationQueue::mainQueue()),
                &block,
            )
        };
        Self { center, token }
    }

    /// For notifications about an app.
    fn for_app(name: &NSNotificationName, handler: impl Fn(App) + 'static) -> Self {
        Self::new(name, move |notification| {
            // SAFETY: a constant exported by AppKit.
            let key = unsafe { NSWorkspaceApplicationKey };
            let app = notification
                .userInfo()
                .and_then(|info| info.objectForKey(key))
                .and_then(|app| app.downcast::<NSRunningApplication>().ok());
            if let Some(app) = app {
                handler(app);
            }
        })
    }
}

impl Drop for Observer {
    fn drop(&mut self) {
        // SAFETY: the token came from this notification center.
        unsafe { self.center.removeObserver(self.token.as_ref()) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn closing_one_of_two_fullscreen_spaces() {
        let owner = |pid, bundle: &str| Some((pid, bundle.to_string()));
        let open = [owner(1, "com.example.a"), None, owner(2, "com.example.b")];
        assert!(still_fullscreen(&owner(1, "com.example.a"), open.iter()));
        // The process identifier was reused by another app.
        assert!(!still_fullscreen(&owner(1, "com.example.b"), open.iter()));
        assert!(!still_fullscreen(&owner(3, "com.example.a"), open.iter()));
        assert!(!still_fullscreen(&None, open.iter()));
    }
}
