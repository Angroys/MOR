//! State shared between the touch thread and the event tap, and the events that are posted.

use std::cell::RefCell;
use std::ffi::c_void;
use std::ptr::{self, NonNull};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::sync::{Mutex, MutexGuard, OnceLock, PoisonError};
use std::time::Instant;

use objc2_core_foundation::{
    CFMachPort, CFRetained, CFRunLoop, CFRunLoopSource, kCFRunLoopCommonModes,
};
use objc2_core_graphics::{
    CGEvent, CGEventField, CGEventTapLocation, CGEventTapOptions, CGEventTapPlacement,
    CGEventTapProxy, CGEventType, CGMouseButton,
};

use crate::gesture::{Button, Gesture, GestureConfig};
use crate::multitouch::Touch;

struct Shared {
    config: GestureConfig,
    gesture: Gesture,
}

static SHARED: OnceLock<Mutex<Shared>> = OnceLock::new();
/// The app in front is on the ignore list. Updated when the front app changes, so the touch
/// thread never has to ask the window server.
static IGNORED_APP: AtomicBool = AtomicBool::new(false);
static DRY_RUN: AtomicBool = AtomicBool::new(false);
static FRAMES: AtomicU64 = AtomicU64::new(0);

pub fn set_dry_run() {
    DRY_RUN.store(true, Relaxed);
}

/// Observe only: no event tap, no posted events, no saved settings, no permission prompt.
pub fn dry_run() -> bool {
    DRY_RUN.load(Relaxed)
}

pub fn frames_seen() -> u64 {
    FRAMES.load(Relaxed)
}

pub fn set_ignored_app(ignored: bool) {
    IGNORED_APP.store(ignored, Relaxed);
}

pub fn set_config(config: GestureConfig) {
    let shared = SHARED.get_or_init(|| {
        Mutex::new(Shared {
            config: config.clone(),
            gesture: Gesture::default(),
        })
    });
    lock(shared).config = config;
}

pub fn cancel_touch() {
    if let Some(shared) = SHARED.get() {
        lock(shared).gesture.cancel_touch();
    }
}

fn lock(shared: &Mutex<Shared>) -> MutexGuard<'_, Shared> {
    shared.lock().unwrap_or_else(PoisonError::into_inner)
}

/// Seconds on a clock that never goes back.
fn now() -> f64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_secs_f64()
}

/// Called on the touch thread.
pub fn touch_frame(touches: &[Touch]) {
    /// More fingers than anyone has, so a frame never needs an allocation.
    const LIMIT: usize = 20;
    FRAMES.fetch_add(1, Relaxed);
    let Some(shared) = SHARED.get() else { return };
    let mut positions = [(0.0, 0.0); LIMIT];
    let count = touches.len().min(LIMIT);
    for (position, touch) in positions.iter_mut().zip(touches) {
        *position = touch.position();
    }
    let click = {
        let Shared { config, gesture } = &mut *lock(shared);
        if IGNORED_APP.load(Relaxed) {
            gesture.cancel_touch();
            false
        } else {
            gesture.frame(config, now(), &positions[..count])
        }
    };
    if click {
        post_middle_click();
    }
}

fn post_middle_click() {
    if dry_run() {
        eprintln!("tap recognized, not posting a middle click");
        return;
    }
    let location = CGEvent::location(CGEvent::new(None).as_deref());
    for kind in [CGEventType::OtherMouseDown, CGEventType::OtherMouseUp] {
        let event = CGEvent::new_mouse_event(None, kind, location, CGMouseButton::Center);
        if event.is_some() {
            CGEvent::post(CGEventTapLocation::HIDEventTap, event.as_deref());
        }
    }
}

/// Rewrites physical clicks. Runs on the main run loop.
unsafe extern "C-unwind" fn mouse_event(
    _: CGEventTapProxy,
    kind: CGEventType,
    event: NonNull<CGEvent>,
    _: *mut c_void,
) -> *mut CGEvent {
    let pass = event.as_ptr();
    let (button, rewritten) = match kind {
        CGEventType::LeftMouseDown | CGEventType::RightMouseDown => {
            (Button::Down, CGEventType::OtherMouseDown)
        }
        CGEventType::LeftMouseUp | CGEventType::RightMouseUp => {
            (Button::Up, CGEventType::OtherMouseUp)
        }
        CGEventType::TapDisabledByTimeout => {
            // macOS turns off a tap that answered too slowly. Clicks would stay unconverted.
            TAP_PORT.with_borrow(|port| {
                if let Some(port) = port {
                    CGEvent::tap_enable(port, true);
                }
            });
            return pass;
        }
        _ => return pass,
    };
    let Some(shared) = SHARED.get() else {
        return pass;
    };
    if lock(shared)
        .gesture
        .button(now(), button, IGNORED_APP.load(Relaxed))
    {
        // SAFETY: the system passes a valid event that this callback may change.
        let event = Some(unsafe { event.as_ref() });
        CGEvent::set_type(event, rewritten);
        CGEvent::set_integer_value_field(
            event,
            CGEventField::MouseEventButtonNumber,
            i64::from(CGMouseButton::Center.0),
        );
    }
    pass
}

thread_local! {
    /// The port of the current tap, for the callback. Only used on the main thread.
    static TAP_PORT: RefCell<Option<CFRetained<CFMachPort>>> = const { RefCell::new(None) };
}

/// The event tap for physical clicks. It exists only while the app is trusted. Main thread only.
pub struct ClickTap {
    port: CFRetained<CFMachPort>,
    source: CFRetained<CFRunLoopSource>,
}

impl ClickTap {
    pub fn new() -> Option<Self> {
        let mask = [
            CGEventType::LeftMouseDown,
            CGEventType::LeftMouseUp,
            CGEventType::RightMouseDown,
            CGEventType::RightMouseUp,
        ]
        .iter()
        .fold(0, |mask, kind| mask | 1 << kind.0);
        // SAFETY: the callback has the right signature and uses no user info.
        let port = unsafe {
            CGEvent::tap_create(
                CGEventTapLocation::HIDEventTap,
                CGEventTapPlacement::HeadInsertEventTap,
                CGEventTapOptions::Default,
                mask,
                Some(mouse_event),
                ptr::null_mut(),
            )
        }?;
        let Some(source) = CFMachPort::new_run_loop_source(None, Some(&port), 0) else {
            port.invalidate();
            return None;
        };
        // SAFETY: a constant exported by CoreFoundation.
        CFRunLoop::main()?.add_source(Some(&source), unsafe { kCFRunLoopCommonModes });
        TAP_PORT.set(Some(port.clone()));
        CGEvent::tap_enable(&port, true);
        Some(Self { port, source })
    }

    pub fn is_valid(&self) -> bool {
        self.port.is_valid()
    }
}

impl Drop for ClickTap {
    fn drop(&mut self) {
        CGEvent::tap_enable(&self.port, false);
        if let Some(run_loop) = CFRunLoop::main() {
            // SAFETY: a constant exported by CoreFoundation.
            run_loop.remove_source(Some(&self.source), unsafe { kCFRunLoopCommonModes });
        }
        self.port.invalidate();
        TAP_PORT.set(None);
    }
}
