// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Levelled logging to stderr and, for the background daemon, syslog.

use std::ffi::CString;
use std::sync::atomic::{AtomicBool, AtomicU8, Ordering::Relaxed};

pub const FATAL: u8 = 0;
pub const ERROR: u8 = 1;
pub const WARNING: u8 = 2;
pub const NOTICE: u8 = 3;
pub const INFO: u8 = 4;
pub const DEBUG: u8 = 5;

static LEVEL: AtomicU8 = AtomicU8::new(WARNING);
static SYSLOG: AtomicBool = AtomicBool::new(false);
static STDERR: AtomicBool = AtomicBool::new(true);

pub fn set_level(level: u8) {
    LEVEL.store(level, Relaxed);
}

pub fn enable_syslog() {
    // SAFETY: the identifier is a static C string, which openlog retains.
    unsafe { libc::openlog(c"mor-usbfluxd".as_ptr(), libc::LOG_PID, libc::LOG_DAEMON) };
    SYSLOG.store(true, Relaxed);
}

pub fn disable_stderr() {
    STDERR.store(false, Relaxed);
}

pub fn enabled(level: u8) -> bool {
    level <= LEVEL.load(Relaxed)
}

pub fn write(level: u8, args: std::fmt::Arguments<'_>) {
    let text = args.to_string();
    if STDERR.load(Relaxed) {
        use std::io::Write;
        // stderr may be closed; logging must never panic.
        let _ = writeln!(std::io::stderr(), "[{level}] {text}");
    }
    if SYSLOG.load(Relaxed)
        && let Ok(text) = CString::new(text)
    {
        let priority = (libc::LOG_CRIT + i32::from(level)).min(libc::LOG_DEBUG);
        // SAFETY: both pointers are valid C strings; the format takes one string.
        unsafe { libc::syslog(priority, c"%s".as_ptr(), text.as_ptr()) };
    }
}

#[macro_export]
macro_rules! log {
    ($level:ident, $($arg:tt)*) => {
        if $crate::log::enabled($crate::log::$level) {
            $crate::log::write($crate::log::$level, format_args!($($arg)*));
        }
    };
}
