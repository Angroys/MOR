//! Starts and stops the listeners as permission, sleep, displays, devices and the login session
//! change. Everything here runs on the main thread and reacts to notifications; nothing polls.

use std::cell::{Cell, RefCell};
use std::ffi::{c_char, c_void};
use std::ptr::{self, NonNull};
use std::time::Duration;

use block2::RcBlock;
use dispatch2::{DispatchQueue, DispatchTime};
use objc2_app_kit::{
    NSRunningApplication, NSWorkspace, NSWorkspaceDidActivateApplicationNotification,
    NSWorkspaceDidWakeNotification, NSWorkspaceSessionDidBecomeActiveNotification,
    NSWorkspaceSessionDidResignActiveNotification,
};
use objc2_application_services::{
    AXIsProcessTrusted, AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt,
};
use objc2_core_foundation::{CFBoolean, CFDictionary, CFRunLoop, kCFRunLoopDefaultMode};
use objc2_core_graphics::{
    CGDirectDisplayID, CGDisplayChangeSummaryFlags, CGDisplayRegisterReconfigurationCallback,
};
use objc2_foundation::{
    NSDistributedNotificationCenter, NSNotification, NSNotificationCenter, NSNotificationName,
    NSOperationQueue, NSString,
};
use objc2_io_kit::{
    IOIteratorNext, IONotificationPort, IOObjectRelease, IOServiceAddMatchingNotification,
    IOServiceMatching, io_iterator_t, kIOFirstMatchNotification, kIOMainPortDefault,
};

use crate::events::{self, ClickTap};
use crate::multitouch::Devices;
use crate::settings::Settings;

/// Trackpads need a moment after the Mac wakes up before they can be attached again.
const WAKE_DELAY: Duration = Duration::from_secs(10);
const DEVICE_DELAY: Duration = Duration::from_secs(2);

thread_local! {
    static STATE: State = State {
        settings: RefCell::new(Settings::load()),
        devices: RefCell::new(None),
        tap: RefCell::new(None),
        trusted: Cell::new(false),
        session_active: Cell::new(true),
        restart: Cell::new(0),
    };
}

struct State {
    settings: RefCell<Settings>,
    devices: RefCell<Option<Devices>>,
    tap: RefCell<Option<ClickTap>>,
    trusted: Cell<bool>,
    /// False while another user is using the screen. Devices that are registered from two
    /// sessions at once stop sending frames.
    session_active: Cell<bool>,
    /// Counts scheduled restarts, so that only the latest one runs.
    restart: Cell<u64>,
}

pub fn log(message: &str) {
    eprintln!("mor-middleclick: {message}");
}

/// Sets everything up. Fails only when the private touch framework is unusable.
pub fn start() -> Result<(), String> {
    let devices = Devices::new()?;
    STATE.with(|state| {
        *state.devices.borrow_mut() = Some(devices);
        events::set_config(state.settings.borrow().gesture.clone());
        state.trusted.set(is_trusted());
    });
    front_app_changed(
        NSWorkspace::sharedWorkspace()
            .frontmostApplication()
            .as_deref(),
    );
    observe_workspace();
    observe_permission();
    observe_devices();
    // SAFETY: the callback has the right signature and ignores its context.
    unsafe { CGDisplayRegisterReconfigurationCallback(Some(display_changed), ptr::null_mut()) };
    start_listeners();
    Ok(())
}

pub fn settings() -> Settings {
    STATE.with(|state| state.settings.borrow().clone())
}

/// Changes the settings in memory. The caller saves what it changed.
pub fn update_settings(change: impl FnOnce(&mut Settings)) {
    STATE.with(|state| {
        let mut settings = state.settings.borrow_mut();
        change(&mut settings);
        events::set_config(settings.gesture.clone());
    });
    front_app_changed(
        NSWorkspace::sharedWorkspace()
            .frontmostApplication()
            .as_deref(),
    );
}

pub fn trusted() -> bool {
    STATE.with(|state| state.trusted.get())
}

fn is_trusted() -> bool {
    // SAFETY: takes no arguments and only reads the permission.
    unsafe { AXIsProcessTrusted() }
}

/// Shows the system's request for Accessibility access.
pub fn ask_for_permission() {
    // SAFETY: a constant exported by the framework, and a dictionary of the documented types.
    unsafe {
        let options =
            CFDictionary::from_slices(&[kAXTrustedCheckOptionPrompt], &[CFBoolean::new(true)]);
        AXIsProcessTrustedWithOptions(Some(options.as_opaque()));
    }
}

/// Reads the permission again and starts or stops the listeners when it changed.
pub fn check_permission() {
    let trusted = is_trusted();
    let changed = STATE.with(|state| state.trusted.replace(trusted) != trusted);
    if changed {
        log(if trusted {
            "Accessibility access granted"
        } else {
            "Accessibility access removed"
        });
        start_listeners();
        crate::menu::permission_changed(trusted);
    }
}

fn start_listeners() {
    STATE.with(|state| {
        let active = state.session_active.get();
        let trusted = state.trusted.get();
        if let Some(devices) = state.devices.borrow_mut().as_mut() {
            // A dry run posts nothing, so it can watch touches without the permission.
            if active && (trusted || events::dry_run()) {
                let count = devices.start();
                log(&format!("listening to {count} touch device(s)"));
            } else {
                devices.stop();
            }
        }
        let mut tap = state.tap.borrow_mut();
        if !active || !trusted || events::dry_run() {
            *tap = None;
        } else if !tap.as_ref().is_some_and(ClickTap::is_valid) {
            // Drop the old tap first: both share the slot that the callback reads.
            *tap = None;
            *tap = ClickTap::new();
            if tap.is_none() {
                log("could not create the event tap; physical clicks are not converted");
            }
        }
    });
}

fn stop_listeners() {
    STATE.with(|state| {
        if let Some(devices) = state.devices.borrow_mut().as_mut() {
            devices.stop();
        }
        *state.tap.borrow_mut() = None;
    });
    events::cancel_touch();
}

/// Restarts the listeners after `delay`. A newer request replaces a waiting one.
fn schedule_restart(delay: Duration, reason: &str) {
    let restart = STATE.with(|state| {
        if !state.session_active.get() {
            return None;
        }
        state.restart.set(state.restart.get() + 1);
        Some(state.restart.get())
    });
    let Some(restart) = restart else { return };
    log(&format!("{reason}, restarting in {} s", delay.as_secs()));
    after(delay, move || {
        if STATE.with(|state| state.restart.get() == restart && state.session_active.get()) {
            stop_listeners();
            start_listeners();
        }
    });
}

/// Runs `work` once on the main queue.
pub fn after(delay: Duration, work: impl FnOnce() + Send + 'static) {
    if let Ok(when) = DispatchTime::try_from(delay) {
        let _ = DispatchQueue::main().after(when, work);
    }
}

fn session_changed(active: bool) {
    STATE.with(|state| {
        state.session_active.set(active);
        // Cancel a waiting restart.
        state.restart.set(state.restart.get() + 1);
    });
    log(if active {
        "session is active"
    } else {
        "session is inactive"
    });
    stop_listeners();
    if active {
        start_listeners();
    }
}

fn front_app_changed(app: Option<&NSRunningApplication>) {
    let bundle = app
        .and_then(|app| app.bundleIdentifier())
        .map(|bundle| bundle.to_string());
    let ignored = bundle.is_some_and(|bundle| {
        STATE.with(|state| state.settings.borrow().ignored.contains(&bundle))
    });
    events::set_ignored_app(ignored);
}

fn observe(
    center: &NSNotificationCenter,
    name: &NSNotificationName,
    handler: impl Fn(&NSNotification) + 'static,
) {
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
    // The observers live as long as the app.
    std::mem::forget(token);
}

fn observe_workspace() {
    let center = NSWorkspace::sharedWorkspace().notificationCenter();
    // SAFETY: constants exported by AppKit.
    let (activated, woke, resigned, became_active) = unsafe {
        (
            NSWorkspaceDidActivateApplicationNotification,
            NSWorkspaceDidWakeNotification,
            NSWorkspaceSessionDidResignActiveNotification,
            NSWorkspaceSessionDidBecomeActiveNotification,
        )
    };
    observe(&center, activated, |_| {
        front_app_changed(
            NSWorkspace::sharedWorkspace()
                .frontmostApplication()
                .as_deref(),
        );
    });
    observe(&center, woke, |_| {
        schedule_restart(WAKE_DELAY, "the Mac woke up")
    });
    observe(&center, resigned, |_| session_changed(false));
    observe(&center, became_active, |_| session_changed(true));
}

/// macOS announces changes to the Accessibility list. The new value can arrive a little later.
fn observe_permission() {
    let center = NSDistributedNotificationCenter::defaultCenter();
    observe(
        &center,
        &NSString::from_str("com.apple.accessibility.api"),
        |_| {
            check_permission();
            for delay in [500, 2000] {
                after(Duration::from_millis(delay), check_permission);
            }
        },
    );
}

/// Reports trackpads and mice that are connected later.
fn observe_devices() {
    let mut kind: [c_char; 128] = [0; 128];
    for (target, byte) in kind.iter_mut().zip(kIOFirstMatchNotification.to_bytes()) {
        *target = *byte as c_char;
    }
    let mut iterator: io_iterator_t = 0;
    // SAFETY: the port is never destroyed, the name is a C string, and the callback ignores its
    // context.
    let result = unsafe {
        let port = IONotificationPort::create(kIOMainPortDefault);
        if let Some(run_loop) = CFRunLoop::main() {
            run_loop.add_source(
                IONotificationPort::run_loop_source(port).as_deref(),
                kCFRunLoopDefaultMode,
            );
        }
        let matching = IOServiceMatching(c"AppleMultitouchDevice".as_ptr());
        IOServiceAddMatchingNotification(
            port,
            &mut kind,
            matching.map(|matching| objc2_core_foundation::CFRetained::cast_unchecked(matching)),
            Some(device_added),
            ptr::null_mut(),
            &mut iterator,
        )
    };
    if result == 0 {
        // The notification only fires again after the current devices are read.
        drain(iterator);
    } else {
        log(&format!(
            "new touch devices will not be noticed (error {result})"
        ));
    }
}

unsafe extern "C-unwind" fn device_added(_: *mut c_void, iterator: io_iterator_t) {
    drain(iterator);
    schedule_restart(DEVICE_DELAY, "a touch device was connected");
}

fn drain(iterator: io_iterator_t) {
    loop {
        match IOIteratorNext(iterator) {
            0 => break,
            service => {
                IOObjectRelease(service);
            }
        }
    }
}

unsafe extern "C-unwind" fn display_changed(
    _: CGDirectDisplayID,
    flags: CGDisplayChangeSummaryFlags,
    _: *mut c_void,
) {
    let relevant = CGDisplayChangeSummaryFlags::SetModeFlag
        | CGDisplayChangeSummaryFlags::AddFlag
        | CGDisplayChangeSummaryFlags::RemoveFlag
        | CGDisplayChangeSummaryFlags::DisabledFlag;
    if flags.intersects(relevant) {
        schedule_restart(DEVICE_DELAY, "the displays changed");
    }
}
