// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Rust port of usbfluxd: merges local and remote usbmuxd instances behind one socket.

pub mod address;
pub mod log;
pub mod mdns;
pub mod proto;
pub mod server;
pub mod socket;

pub const SYSTEM_SOCKET: &str = "/var/run/usbmuxd";
