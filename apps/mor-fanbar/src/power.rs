// SPDX-License-Identifier: GPL-3.0-only

//! Sleep and wake notifications. A fan left in manual mode through sleep can make the SMC
//! refuse every later mode change, so the fans go back to macOS first, as in the original.

use std::ffi::c_void;
use std::ptr::null_mut;
use std::sync::mpsc;
use std::thread;

use objc2_core_foundation::{CFRetained, CFRunLoop, CFRunLoopSource, kCFRunLoopDefaultMode};

const CAN_SLEEP: u32 = 0xE000_0270;
const WILL_SLEEP: u32 = 0xE000_0280;
const HAS_POWERED_ON: u32 = 0xE000_0300;

type Callback = extern "C" fn(*mut c_void, u32, u32, *mut c_void);

#[link(name = "IOKit", kind = "framework")]
unsafe extern "C" {
    fn IORegisterForSystemPower(
        context: *mut c_void,
        port: *mut *mut c_void,
        callback: Callback,
        notifier: *mut u32,
    ) -> u32;
    fn IONotificationPortGetRunLoopSource(port: *mut c_void) -> *mut CFRunLoopSource;
    fn IOAllowPowerChange(root: u32, id: isize) -> i32;
}

struct Watcher {
    root: u32,
    handler: Box<dyn Fn(bool) + Send>,
}

extern "C" fn callback(context: *mut c_void, _service: u32, message: u32, id: *mut c_void) {
    // SAFETY: `context` is the `Watcher` leaked by `watch`, only ever used on its thread.
    let watcher = unsafe { &*context.cast::<Watcher>() };
    match message {
        WILL_SLEEP => (watcher.handler)(true),
        HAS_POWERED_ON => (watcher.handler)(false),
        CAN_SLEEP => {}
        _ => return,
    }
    if message != HAS_POWERED_ON {
        // SAFETY: these two messages must be answered with the id they carry.
        unsafe { IOAllowPowerChange(watcher.root, id as isize) };
    }
}

/// Calls the handler with true before the Mac sleeps, which waits for it to return, and
/// with false after it wakes. Runs on its own thread until the process ends.
pub fn watch(handler: impl Fn(bool) + Send + 'static) -> Result<(), String> {
    let (sender, receiver) = mpsc::channel();
    thread::spawn(move || {
        let watcher = Box::into_raw(Box::new(Watcher {
            root: 0,
            handler: Box::new(handler),
        }));
        let mut port = null_mut();
        let mut notifier = 0;
        // SAFETY: the watcher is never freed. No callback can run before CFRunLoop::run, so
        // storing `root` does not race. The source is owned by the port, hence the retain.
        let source = unsafe {
            (*watcher).root =
                IORegisterForSystemPower(watcher.cast(), &mut port, callback, &mut notifier);
            if (*watcher).root == 0 {
                None
            } else {
                std::ptr::NonNull::new(IONotificationPortGetRunLoopSource(port))
                    .map(|source| CFRetained::retain(source))
            }
        };
        let run_loop = CFRunLoop::current();
        let (Some(source), Some(run_loop)) = (source, run_loop) else {
            let _ = sender.send(false);
            return;
        };
        // SAFETY: reading a constant that CoreFoundation initialises at load time.
        run_loop.add_source(Some(&source), unsafe { kCFRunLoopDefaultMode });
        let _ = sender.send(true);
        CFRunLoop::run();
    });
    match receiver.recv() {
        Ok(true) => Ok(()),
        _ => Err("cannot watch for system sleep, so fan control would be unsafe".into()),
    }
}
