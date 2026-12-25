//! Bindings to the private MultitouchSupport framework.
//!
//! The framework is loaded at run time, so a macOS update that removes it produces an error
//! message instead of an app that cannot launch.

use std::ffi::{CStr, c_int, c_void};
use std::ptr::NonNull;

use objc2_core_foundation::{CFArray, CFRetained};

#[repr(C)]
#[derive(Clone, Copy)]
struct Vector {
    x: f32,
    y: f32,
    velocity_x: f32,
    velocity_y: f32,
}

/// One finger in a frame, as the framework lays it out.
#[repr(C)]
#[derive(Clone, Copy)]
pub struct Touch {
    frame: i32,
    timestamp: f64,
    identifier: i32,
    stage: i32,
    finger: i32,
    hand: i32,
    normalized: Vector,
    total: f32,
    pressure: f32,
    angle: f32,
    major_axis: f32,
    minor_axis: f32,
    absolute: Vector,
    unknown: [i32; 2],
    density: f32,
}

impl Touch {
    /// Position on the trackpad, from 0 to 1 in both directions.
    pub fn position(&self) -> (f32, f32) {
        (self.normalized.x, self.normalized.y)
    }
}

type Device = *const c_void;
type FrameCallback = unsafe extern "C" fn(Device, *const Touch, c_int, f64, c_int);

struct Api {
    create_list: unsafe extern "C" fn() -> *mut CFArray,
    register: unsafe extern "C" fn(Device, FrameCallback) -> bool,
    unregister: unsafe extern "C" fn(Device, FrameCallback) -> bool,
    start: unsafe extern "C" fn(Device, c_int),
    stop: unsafe extern "C" fn(Device),
}

const FRAMEWORK: &CStr =
    c"/System/Library/PrivateFrameworks/MultitouchSupport.framework/MultitouchSupport";

impl Api {
    fn load() -> Result<Self, String> {
        // SAFETY: a constant path to a system framework, never closed.
        let handle = unsafe { libc::dlopen(FRAMEWORK.as_ptr(), libc::RTLD_LAZY) };
        if handle.is_null() {
            return Err("the MultitouchSupport framework is not available".into());
        }
        let symbol = |name: &CStr| {
            // SAFETY: `handle` is a valid library handle.
            let symbol = unsafe { libc::dlsym(handle, name.as_ptr()) };
            if symbol.is_null() {
                Err(format!(
                    "MultitouchSupport has no {}",
                    name.to_string_lossy()
                ))
            } else {
                Ok(symbol)
            }
        };
        // SAFETY: the signatures match the community headers for this undocumented framework.
        unsafe {
            Ok(Self {
                create_list: std::mem::transmute::<
                    *mut c_void,
                    unsafe extern "C" fn() -> *mut CFArray,
                >(symbol(c"MTDeviceCreateList")?),
                register: std::mem::transmute::<
                    *mut c_void,
                    unsafe extern "C" fn(Device, FrameCallback) -> bool,
                >(symbol(c"MTRegisterContactFrameCallback")?),
                unregister: std::mem::transmute::<
                    *mut c_void,
                    unsafe extern "C" fn(Device, FrameCallback) -> bool,
                >(symbol(c"MTUnregisterContactFrameCallback")?),
                start: std::mem::transmute::<*mut c_void, unsafe extern "C" fn(Device, c_int)>(
                    symbol(c"MTDeviceStart")?,
                ),
                stop: std::mem::transmute::<*mut c_void, unsafe extern "C" fn(Device)>(symbol(
                    c"MTDeviceStop",
                )?),
            })
        }
    }
}

/// Runs on a framework thread for every report while a finger is near the trackpad.
unsafe extern "C" fn frame(_: Device, touches: *const Touch, count: c_int, _: f64, _: c_int) {
    let touches = match usize::try_from(count) {
        // SAFETY: the framework passes `count` touches that stay valid during the callback.
        Ok(count) if count > 0 && !touches.is_null() => unsafe {
            std::slice::from_raw_parts(touches, count)
        },
        _ => &[],
    };
    crate::events::touch_frame(touches);
}

/// The trackpads and mice that send touch frames.
pub struct Devices {
    api: Api,
    active: Option<CFRetained<CFArray>>,
    /// The list from before the last stop. The framework thread may still be returning from a
    /// callback when a device stops, so its memory is kept for one more start and stop cycle.
    retired: Option<CFRetained<CFArray>>,
}

impl Devices {
    pub fn new() -> Result<Self, String> {
        Ok(Self {
            api: Api::load()?,
            active: None,
            retired: None,
        })
    }

    /// Starts every attached device and returns how many there are.
    pub fn start(&mut self) -> usize {
        self.stop();
        // SAFETY: MTDeviceCreateList returns a CFArray that the caller owns, or null.
        let list = NonNull::new(unsafe { (self.api.create_list)() })
            .map(|list| unsafe { CFRetained::from_raw(list) });
        let Some(list) = list else { return 0 };
        let devices = pointers(&list);
        for &device in &devices {
            // SAFETY: `list` keeps the device alive, and `frame` has the expected signature.
            unsafe {
                (self.api.register)(device, frame);
                (self.api.start)(device, 0);
            }
        }
        self.active = Some(list);
        devices.len()
    }

    pub fn stop(&mut self) {
        let Some(list) = self.active.take() else {
            return;
        };
        for device in pointers(&list) {
            // SAFETY: the device was started in `start` and is still retained by `list`.
            unsafe {
                (self.api.unregister)(device, frame);
                (self.api.stop)(device);
            }
        }
        self.retired = Some(list);
    }
}

fn pointers(list: &CFArray) -> Vec<Device> {
    // SAFETY: the index is always within the bounds of the array.
    (0..list.count())
        .map(|index| unsafe { list.value_at_index(index) })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn touch_layout_matches_the_c_header() {
        assert_eq!(size_of::<Touch>(), 96);
        assert_eq!(std::mem::offset_of!(Touch, normalized), 32);
        assert_eq!(std::mem::offset_of!(Touch, absolute), 68);
        assert_eq!(std::mem::offset_of!(Touch, density), 92);
    }

    /// Needs a real trackpad: `cargo test -p mor-middleclick -- --ignored`
    #[test]
    #[ignore = "uses the trackpad of this Mac"]
    fn devices_can_be_restarted() {
        let mut devices = Devices::new().unwrap();
        let first = devices.start();
        assert!(first > 0);
        for _ in 0..3 {
            devices.stop();
            assert_eq!(devices.start(), first);
        }
        devices.stop();
        devices.stop();
    }
}
