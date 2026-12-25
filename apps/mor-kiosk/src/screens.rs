//! Displays, lock state and idle time.

use crate::{chrome::Bounds, config::DisplayIds};
use objc2::{MainThreadMarker, rc::Retained, runtime::AnyObject};
use objc2_app_kit::NSScreen;
use objc2_foundation::{NSDictionary, NSNumber, NSRect, NSString, ns_string};

const COMBINED_SESSION: i32 = 0;
const ANY_INPUT: u32 = !0;

#[link(name = "CoreGraphics", kind = "framework")]
unsafe extern "C" {
    fn CGDisplayIsBuiltin(display: u32) -> u32;
    fn CGDisplayVendorNumber(display: u32) -> u32;
    fn CGDisplayModelNumber(display: u32) -> u32;
    fn CGDisplaySerialNumber(display: u32) -> u32;
    fn CGSessionCopyCurrentDictionary() -> *mut NSDictionary<NSString, AnyObject>;
    fn CGEventSourceSecondsSinceLastEventType(state: i32, event: u32) -> f64;
}

pub fn ids(screen: &NSScreen) -> Option<DisplayIds> {
    let id = screen.deviceDescription().objectForKey(ns_string!("NSScreenNumber"))?;
    let id = id.downcast::<NSNumber>().ok()?.as_u32();
    // SAFETY: these accept any number and report unknown displays as such.
    unsafe {
        Some(DisplayIds {
            builtin: CGDisplayIsBuiltin(id) != 0,
            vendor: CGDisplayVendorNumber(id),
            model: CGDisplayModelNumber(id),
            serial: CGDisplaySerialNumber(id),
        })
    }
}

/// The built-in panel disappears from the list when the lid closes.
pub fn lid_closed(mtm: MainThreadMarker) -> bool {
    let screens = NSScreen::screens(mtm);
    !screens.is_empty() && !screens.iter().any(|s| ids(&s).is_some_and(|d| d.builtin))
}

pub fn locked() -> bool {
    // SAFETY: a "Copy" function: the caller owns the result. CFDictionary is toll-free bridged.
    let session = unsafe { Retained::from_raw(CGSessionCopyCurrentDictionary()) };
    session
        .and_then(|s| s.objectForKey(ns_string!("CGSSessionScreenIsLocked")))
        .and_then(|v| v.downcast::<NSNumber>().ok())
        .is_some_and(|v| v.as_bool())
}

pub fn idle_seconds() -> f64 {
    // SAFETY: plain query without pointers.
    unsafe { CGEventSourceSecondsSinceLastEventType(COMBINED_SESSION, ANY_INPUT) }
}

/// AppKit counts up from the bottom of the main display, Chrome down from its top.
pub fn top_left_bounds(frame: NSRect, main_height: f64) -> Bounds {
    Bounds {
        x: frame.origin.x as i64,
        y: (main_height - (frame.origin.y + frame.size.height)) as i64,
        width: frame.size.width as i64,
        height: frame.size.height as i64,
    }
}

pub fn chrome_bounds(screen: &NSScreen, mtm: MainThreadMarker) -> Bounds {
    let frame = screen.frame();
    let main = NSScreen::screens(mtm).firstObject().map_or(frame, |s| s.frame());
    top_left_bounds(frame, main.origin.y + main.size.height)
}

pub fn list(mtm: MainThreadMarker) {
    for s in NSScreen::screens(mtm) {
        let Some(d) = ids(&s) else { continue };
        let size = s.frame().size;
        println!(
            "{}: {}x{}, vendor {}, model {}, serial {}{}",
            s.localizedName(),
            size.width,
            size.height,
            d.vendor,
            d.model,
            d.serial,
            if d.builtin { " (built-in, never used)" } else { "" }
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use objc2_foundation::{NSPoint, NSSize};

    #[test]
    fn flips_the_vertical_axis() {
        let b = top_left_bounds(NSRect::new(NSPoint::new(-1920.0, 982.0), NSSize::new(1920.0, 1080.0)), 982.0);
        assert_eq!((b.x, b.y, b.width, b.height), (-1920, -1080, 1920, 1080));
    }
}
