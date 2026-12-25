//! Small safe wrappers for the Accessibility calls the agent needs.

use std::ffi::c_void;
use std::ptr::{self, NonNull};

use objc2_application_services::{AXError, AXObserver, AXUIElement};
use objc2_core_foundation::{
    CFArray, CFBoolean, CFRetained, CFRunLoop, CFRunLoopSource, CFString, CFType,
    kCFRunLoopCommonModes,
};

use crate::policy::{RestoreWindow, WindowState, combine_windows, restore_window_index};

const FULL_SCREEN: &str = "AXFullScreen";
/// An app that does not answer must not hold up the agent.
const TIMEOUT: f32 = 0.25;

pub type Element = CFRetained<AXUIElement>;

/// Applies the timeout to every element of this process.
pub fn limit_waiting() {
    // SAFETY: plain calls on an element that lives until the end of the statement.
    unsafe { AXUIElement::new_system_wide().set_messaging_timeout(TIMEOUT) };
}

pub fn application(pid: i32) -> Element {
    // SAFETY: any process identifier is allowed.
    unsafe { AXUIElement::new_application(pid) }
}

fn attribute(element: &AXUIElement, name: &str) -> Option<CFRetained<CFType>> {
    let mut value: *const CFType = ptr::null();
    // SAFETY: on success the call stores a value that the caller owns.
    unsafe {
        let error =
            element.copy_attribute_value(&CFString::from_str(name), NonNull::from(&mut value));
        let value = NonNull::new(value.cast_mut()).map(|value| CFRetained::from_raw(value));
        value.filter(|_| error == AXError::Success)
    }
}

fn element(value: CFRetained<CFType>) -> Option<Element> {
    value.downcast::<AXUIElement>().ok()
}

fn boolean(element: &AXUIElement, name: &str) -> Option<bool> {
    attribute(element, name)?
        .downcast_ref::<CFBoolean>()
        .map(CFBoolean::as_bool)
}

pub fn fullscreen(window: &AXUIElement) -> WindowState {
    match boolean(window, FULL_SCREEN) {
        Some(true) => WindowState::Fullscreen,
        Some(false) => WindowState::Windowed,
        None => WindowState::Unknown,
    }
}

pub fn can_set_fullscreen(window: &AXUIElement) -> bool {
    let mut settable = 0;
    // SAFETY: the call only writes the flag.
    let error = unsafe {
        window.is_attribute_settable(
            &CFString::from_str(FULL_SCREEN),
            NonNull::from(&mut settable),
        )
    };
    error == AXError::Success && settable != 0
}

pub fn set_fullscreen(window: &AXUIElement, on: bool) {
    // SAFETY: the attribute is a boolean. A failure shows up when the state is read back.
    unsafe {
        window.set_attribute_value(
            &CFString::from_str(FULL_SCREEN),
            CFBoolean::new(on).as_ref(),
        )
    };
}

pub fn focused_window(app: &AXUIElement) -> Option<Element> {
    element(attribute(app, "AXFocusedWindow")?)
}

pub fn windows(app: &AXUIElement) -> Option<Vec<Element>> {
    let value = attribute(app, "AXWindows")?;
    let array = value.downcast_ref::<CFArray>()?;
    // SAFETY: Accessibility arrays only contain CFTypes.
    let array: &CFArray<CFType> = unsafe { array.cast_unchecked() };
    Some(array.iter().filter_map(element).collect())
}

pub fn is_standard(window: &AXUIElement) -> bool {
    subrole(window).is_some_and(|subrole| subrole == "AXStandardWindow")
}

fn subrole(window: &AXUIElement) -> Option<String> {
    attribute(window, "AXSubrole")?
        .downcast_ref::<CFString>()
        .map(|subrole| subrole.to_string())
}

/// The state of one window, or `None` when it does not count: it is minimized or not standard.
/// The second case is an answer too, so it is kept apart from a window that did not answer.
pub fn window_state(window: &AXUIElement) -> Option<WindowState> {
    let Some(subrole) = subrole(window) else {
        return Some(WindowState::Unknown);
    };
    if subrole != "AXStandardWindow" {
        return None;
    }
    match boolean(window, "AXMinimized") {
        None => Some(WindowState::Unknown),
        Some(true) => None,
        Some(false) => Some(fullscreen(window)),
    }
}

/// Full screen if any window is; unknown without a window that counts.
pub fn application_state(pid: i32) -> WindowState {
    let states = windows(&application(pid)).unwrap_or_default();
    states
        .iter()
        .filter_map(|window| window_state(window))
        .reduce(combine_windows)
        .unwrap_or(WindowState::Unknown)
}

/// The window to restore in an app that replaced its first window.
pub fn settled_window(app: &AXUIElement) -> Option<Element> {
    let mut windows = windows(app)?;
    let main = attribute(app, "AXMainWindow").and_then(element);
    let focused = focused_window(app);
    let facts: Vec<RestoreWindow> = windows
        .iter()
        .map(|window| RestoreWindow {
            standard: is_standard(window),
            minimized: boolean(window, "AXMinimized") != Some(false),
            main: Some(window) == main.as_ref(),
            focused: Some(window) == focused.as_ref(),
            has_children: attribute(window, "AXChildren").is_some_and(|children| {
                children
                    .downcast_ref::<CFArray>()
                    .is_some_and(|children| !children.is_empty())
            }),
        })
        .collect();
    restore_window_index(&facts).map(|index| windows.swap_remove(index))
}

/// Calls [`crate::agent::windows_changed`] when the windows of one app change.
pub struct Observer {
    observer: CFRetained<AXObserver>,
    source: CFRetained<CFRunLoopSource>,
    session: u64,
}

impl Observer {
    /// `session` comes back in the callback, so a late callback cannot reach a newer session.
    pub fn new(pid: i32, app: &AXUIElement, session: u64) -> Option<Self> {
        let mut observer: *mut AXObserver = ptr::null_mut();
        // SAFETY: on success the call stores an observer that the caller owns.
        let observer = unsafe {
            let error = AXObserver::create(pid, Some(changed), NonNull::from(&mut observer));
            let observer = NonNull::new(observer).map(|observer| CFRetained::from_raw(observer));
            observer.filter(|_| error == AXError::Success)
        }?;
        // SAFETY: a plain getter.
        let source = unsafe { observer.run_loop_source() };
        let this = Self {
            observer,
            source,
            session,
        };
        for name in [
            "AXFocusedWindowChanged",
            "AXWindowCreated",
            "AXMainWindowChanged",
        ] {
            this.watch(app, name);
        }
        // SAFETY: a constant exported by CoreFoundation.
        CFRunLoop::main()?.add_source(Some(&this.source), unsafe { kCFRunLoopCommonModes });
        Some(this)
    }

    fn watch(&self, element: &AXUIElement, name: &str) {
        let context = ptr::without_provenance_mut(self.session as usize);
        // SAFETY: the context is a number that is never dereferenced.
        unsafe {
            self.observer
                .add_notification(element, &CFString::from_str(name), context)
        };
    }

    pub fn watch_window(&self, window: &AXUIElement) {
        self.watch(window, "AXUIElementDestroyed");
    }
}

impl Drop for Observer {
    fn drop(&mut self) {
        if let Some(run_loop) = CFRunLoop::main() {
            // SAFETY: a constant exported by CoreFoundation.
            run_loop.remove_source(Some(&self.source), unsafe { kCFRunLoopCommonModes });
        }
    }
}

unsafe extern "C-unwind" fn changed(
    _: NonNull<AXObserver>,
    _: NonNull<AXUIElement>,
    _: NonNull<CFString>,
    context: *mut c_void,
) {
    crate::agent::windows_changed(context.addr() as u64);
}
