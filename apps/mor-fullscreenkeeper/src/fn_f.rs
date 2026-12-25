//! Force fn-F: makes fn-F switch full screen in apps that ignore the shortcut.
//!
//! The HID manager only reports the fn key. The event tap, which sees other keys, is on only
//! while fn is down, so normal typing never wakes this process. Main thread only.

use std::cell::{Cell, RefCell};
use std::ffi::c_void;
use std::ptr::{self, NonNull};

use dispatch2::DispatchQueue;
use objc2_app_kit::NSRunningApplication;
use objc2_core_foundation::{
    CFArray, CFDictionary, CFMachPort, CFNumber, CFRetained, CFRunLoop, CFRunLoopSource, CFString,
    kCFRunLoopCommonModes,
};
use objc2_core_graphics::{
    CGEvent, CGEventField, CGEventTapLocation, CGEventTapOptions, CGEventTapPlacement,
    CGEventTapProxy, CGEventType,
};
use objc2_io_kit::{
    IOHIDAccessType, IOHIDCheckAccess, IOHIDManager, IOHIDRequestAccess, IOHIDRequestType,
    IOHIDValue, IOReturn,
};

use crate::policy::{FnFAction, KEY_F, Key, WindowState, fn_f_action};
use crate::{agent, ax};

/// The fn key: Apple's vendor page for top case keys, on built-in and external keyboards.
const FN_PAGES: [u32; 2] = [0xFF, 0xFF00];
const FN_USAGE: u32 = 0x03;
const GENERIC_DESKTOP_PAGE: i32 = 0x01;
const KEYBOARD_USAGE: i32 = 0x06;
/// How long F stays swallowed when its release does not arrive after fn was released.
const RELEASE_TIMEOUT: f64 = 1.0;

struct Watcher {
    hid: CFRetained<IOHIDManager>,
    tap: CFRetained<CFMachPort>,
    source: CFRetained<CFRunLoopSource>,
}

#[derive(Default)]
struct State {
    watcher: RefCell<Option<Watcher>>,
    /// The tap that the callbacks turn on and off.
    tap: RefCell<Option<CFRetained<CFMachPort>>>,
    tap_wanted: Cell<bool>,
    fn_down: Cell<bool>,
    /// The press of F was taken from the app, so its release is taken too.
    swallowed_down: Cell<bool>,
    /// Counts fn changes, so that an old release timeout does nothing.
    release: Cell<u64>,
}

thread_local! {
    static STATE: State = State::default();
}

/// Input Monitoring lets this process see the fn key.
pub fn has_access() -> bool {
    IOHIDCheckAccess(IOHIDRequestType::ListenEvent) == IOHIDAccessType::Granted
}

/// Shows the system's request for Input Monitoring.
pub fn ask_for_access() {
    IOHIDRequestAccess(IOHIDRequestType::ListenEvent);
}

pub fn is_running() -> bool {
    STATE.with(|state| state.watcher.borrow().is_some())
}

/// Starts or stops watching for fn-F.
pub fn update(wanted: bool) {
    if !wanted || !has_access() {
        stop();
    } else if !is_running() {
        let watcher = Watcher::new();
        if watcher.is_none() {
            STATE.with(|state| *state.tap.borrow_mut() = None);
            crate::log(|| "could not watch the fn key".into());
        }
        STATE.with(|state| *state.watcher.borrow_mut() = watcher);
    }
}

fn stop() {
    STATE.with(|state| {
        state.release.set(state.release.get() + 1);
        state.tap_wanted.set(false);
        state.fn_down.set(false);
        state.swallowed_down.set(false);
        let (watcher, tap) = (state.watcher.take(), state.tap.take());
        drop((watcher, tap));
    });
}

impl State {
    fn enable_tap(&self, enable: bool) {
        // Store the intent first: turning a tap off can call the callback at once.
        if self.tap_wanted.replace(enable) != enable {
            let tap = self.tap.borrow().clone();
            if let Some(tap) = tap {
                CGEvent::tap_enable(&tap, enable);
            }
        }
    }

    fn fn_changed(&self, down: bool) {
        if self.fn_down.replace(down) == down {
            return;
        }
        let release = self.release.get() + 1;
        self.release.set(release);
        if !down && self.swallowed_down.get() {
            // Keep taking F until it is released, even when fn is released first.
            agent::after(RELEASE_TIMEOUT, move || {
                STATE.with(|state| {
                    if state.release.get() == release {
                        state.swallowed_down.set(false);
                        state.enable_tap(false);
                    }
                });
            });
        }
        self.enable_tap(down || self.swallowed_down.get());
    }

    /// Returns true when the app must not get this key event.
    fn key(&self, event: &CGEvent, down: bool) -> bool {
        let field = |field| CGEvent::integer_value_field(Some(event), field);
        let code = field(CGEventField::KeyboardEventKeycode);
        if !self.tap_wanted.get() || code != KEY_F {
            return false;
        }
        let key = Key {
            code,
            flags: CGEvent::flags(Some(event)).0,
            down,
            repeat: field(CGEventField::KeyboardEventAutorepeat) != 0,
        };
        let pid = field(CGEventField::EventTargetUnixProcessID) as i32;
        let known = NSRunningApplication::runningApplicationWithProcessIdentifier(pid)
            .is_some_and(|app| agent::bundle_of(&app).is_some());
        let own = pid == std::process::id() as i32;
        let action = fn_f_action(key, !known || own, self.swallowed_down.get());
        if action == FnFAction::Pass {
            return false;
        }
        self.swallowed_down.set(down);
        if !down {
            self.release.set(self.release.get() + 1);
            if !self.fn_down.get() {
                self.enable_tap(false);
            }
        }
        if action == FnFAction::Toggle {
            // Accessibility calls can be slow, and a slow callback holds up the keyboard.
            DispatchQueue::main().exec_async(move || toggle(pid));
        }
        true
    }
}

fn toggle(pid: i32) {
    let Some(window) = ax::focused_window(&ax::application(pid)) else {
        return;
    };
    let state = ax::fullscreen(&window);
    if state != WindowState::Unknown && ax::can_set_fullscreen(&window) {
        ax::set_fullscreen(&window, state == WindowState::Windowed);
    }
}

fn numbers(entries: &[(&str, i32)]) -> CFRetained<CFDictionary<CFString, CFNumber>> {
    let keys: Vec<_> = entries
        .iter()
        .map(|(key, _)| CFString::from_str(key))
        .collect();
    let values: Vec<_> = entries
        .iter()
        .map(|(_, value)| CFNumber::new_i32(*value))
        .collect();
    let keys: Vec<&CFString> = keys.iter().map(|key| &**key).collect();
    let values: Vec<&CFNumber> = values.iter().map(|value| &**value).collect();
    CFDictionary::from_slices(&keys, &values)
}

impl Watcher {
    fn new() -> Option<Self> {
        let mask = 1 << CGEventType::KeyDown.0 | 1 << CGEventType::KeyUp.0;
        // SAFETY: the callback has the right signature and uses no context.
        let tap = unsafe {
            CGEvent::tap_create(
                CGEventTapLocation::SessionEventTap,
                CGEventTapPlacement::HeadInsertEventTap,
                CGEventTapOptions::Default,
                mask,
                Some(key_event),
                ptr::null_mut(),
            )
        }?;
        // A new tap is on. Turn it off before it can receive anything.
        CGEvent::tap_enable(&tap, false);
        STATE.with(|state| *state.tap.borrow_mut() = Some(tap.clone()));
        let run_loop = CFRunLoop::main()?;
        // SAFETY: a constant exported by CoreFoundation.
        let mode = unsafe { kCFRunLoopCommonModes }?;
        let Some(source) = CFMachPort::new_run_loop_source(None, Some(&tap), 0) else {
            tap.invalidate();
            return None;
        };

        let hid = IOHIDManager::new(None, 0);
        // Only the fn key enters the queue, so other keys never reach this process here.
        let elements =
            FN_PAGES.map(|page| numbers(&[("UsagePage", page as i32), ("Usage", FN_USAGE as i32)]));
        let elements = CFArray::from_retained_objects(&elements);
        let devices = numbers(&[
            ("DeviceUsagePage", GENERIC_DESKTOP_PAGE),
            ("DeviceUsage", KEYBOARD_USAGE),
        ]);
        // SAFETY: the dictionaries have the documented types, and the callback uses no context.
        unsafe {
            hid.set_input_value_matching_multiple(Some(elements.as_opaque()));
            hid.set_device_matching(Some(devices.as_opaque()));
            hid.register_input_value_callback(Some(fn_key), ptr::null_mut());
            hid.schedule_with_run_loop(&run_loop, mode);
        }
        run_loop.add_source(Some(&source), Some(mode));
        // From here on, dropping the watcher cleans up.
        let this = Self { hid, tap, source };
        (this.hid.open(0) == 0).then_some(this)
    }
}

impl Drop for Watcher {
    fn drop(&mut self) {
        CGEvent::tap_enable(&self.tap, false);
        // SAFETY: a constant exported by CoreFoundation.
        if let (Some(run_loop), Some(mode)) = (CFRunLoop::main(), unsafe { kCFRunLoopCommonModes })
        {
            // SAFETY: the manager was scheduled with the same arguments.
            unsafe { self.hid.unschedule_from_run_loop(&run_loop, mode) };
            run_loop.remove_source(Some(&self.source), Some(mode));
        }
        self.hid.close(0);
        self.tap.invalidate();
    }
}

unsafe extern "C-unwind" fn fn_key(
    _: *mut c_void,
    result: IOReturn,
    _: *mut c_void,
    value: NonNull<IOHIDValue>,
) {
    // SAFETY: the HID manager passes a valid value.
    let value = unsafe { value.as_ref() };
    let element = value.element();
    let is_fn = FN_PAGES.contains(&element.usage_page()) && element.usage() == FN_USAGE;
    if result != 0 || !is_fn {
        return;
    }
    match value.integer_value() {
        0 => STATE.with(|state| state.fn_changed(false)),
        1 => STATE.with(|state| state.fn_changed(true)),
        _ => {}
    }
}

unsafe extern "C-unwind" fn key_event(
    _: CGEventTapProxy,
    kind: CGEventType,
    event: NonNull<CGEvent>,
    _: *mut c_void,
) -> *mut CGEvent {
    let swallow = STATE.with(|state| match kind {
        CGEventType::KeyDown | CGEventType::KeyUp => {
            // SAFETY: the system passes a valid event.
            state.key(unsafe { event.as_ref() }, kind == CGEventType::KeyDown)
        }
        CGEventType::TapDisabledByTimeout => {
            // Once per fn press is enough: the next press turns the tap on again.
            state.tap_wanted.set(false);
            state.swallowed_down.set(false);
            false
        }
        _ => false,
    });
    if swallow {
        ptr::null_mut()
    } else {
        event.as_ptr()
    }
}
