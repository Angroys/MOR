// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): Sources/AppleSMC/AppleSMC.c and
// the key store in Sources/FanBarHelper/SMCFanDriver.swift.

//! AppleSMC access. Everything that talks to the kernel is in this file.
//!
//! [`AppleSmc`] can only read. Writing needs a [`WritableAppleSmc`], which can only be
//! opened with a [`FanWriteConsent`], which only the explicit command line flag creates.

use std::collections::HashMap;
use std::ffi::{CStr, c_char, c_void};
use std::fmt;
use std::sync::{Mutex, MutexGuard, PoisonError};

/// AppleSMC's "key not found" (0x84), offset so it cannot be confused with an IOReturn.
pub const KEY_NOT_FOUND: i32 = 0x10084;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SmcValue {
    /// Four character type code, such as `flt ` or `fpe2`.
    pub data_type: [u8; 4],
    size: usize,
    bytes: [u8; 32],
}

impl SmcValue {
    /// Bytes beyond the SMC's 32 byte limit are dropped.
    pub fn new(data_type: [u8; 4], data: &[u8]) -> Self {
        let size = data.len().min(32);
        let mut bytes = [0; 32];
        bytes[..size].copy_from_slice(&data[..size]);
        Self {
            data_type,
            size,
            bytes,
        }
    }

    pub fn bytes(&self) -> &[u8] {
        &self.bytes[..self.size]
    }

    /// The same key's type and size with new contents, zero padded.
    pub fn with_bytes(&self, data: &[u8]) -> Self {
        let mut bytes = [0; 32];
        let count = data.len().min(self.size);
        bytes[..count].copy_from_slice(&data[..count]);
        Self { bytes, ..*self }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum SmcError {
    Unavailable(i32),
    Operation(String, i32),
    InvalidValue(String),
    UnlockTimeout(usize),
    ModeKeyMissing,
    Interrupted,
}

impl SmcError {
    pub fn is_key_not_found(&self) -> bool {
        matches!(self, Self::Operation(_, KEY_NOT_FOUND))
    }
}

impl fmt::Display for SmcError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unavailable(code) => write!(f, "cannot connect to AppleSMC ({code:#x})"),
            Self::Operation(key, KEY_NOT_FOUND) => write!(f, "this Mac has no SMC key {key}"),
            Self::Operation(key, code) => write!(f, "SMC operation on {key} failed ({code:#x})"),
            Self::InvalidValue(what) => write!(f, "invalid SMC data or request for {what}"),
            Self::UnlockTimeout(fan) => {
                write!(f, "timed out unlocking manual mode for fan {}", fan + 1)
            }
            Self::ModeKeyMissing => {
                write!(
                    f,
                    "this Mac has no fan mode key, so manual fan control is unavailable"
                )
            }
            Self::Interrupted => write!(f, "stopped before the fans were taken over"),
        }
    }
}

impl std::error::Error for SmcError {}

pub trait SmcRead: Send + Sync {
    fn read(&self, key: &str) -> Result<SmcValue, SmcError>;
}

pub trait SmcWrite: SmcRead {
    fn write(&self, key: &str, value: &SmcValue) -> Result<(), SmcError>;
}

/// Proof that the user passed the explicit flag that allows fan writes.
pub struct FanWriteConsent(());

impl FanWriteConsent {
    pub fn from_flag(enabled: bool) -> Option<Self> {
        enabled.then_some(Self(()))
    }
}

/// The only keys this program may ever write: fan targets, fan modes and the unlock key.
pub fn is_writable_key(key: &str) -> bool {
    matches!(key, "Ftst" | "FS! ")
        || matches!(
            key.as_bytes(),
            [b'F', b'0'..=b'7', b'T', b'g'] | [b'F', b'0'..=b'7', b'M' | b'm', b'd']
        )
}

// AppleSMC's undocumented external method ABI.
#[repr(C)]
#[derive(Clone, Copy, Default)]
struct KeyInfo {
    data_size: u32,
    data_type: u32,
    data_attributes: u8,
}

#[repr(C)]
#[derive(Clone, Copy, Default)]
struct Param {
    key: u32,
    version: [u16; 3],
    plimit_size: u16,
    plimit: [u32; 4],
    key_info: KeyInfo,
    result: u8,
    status: u8,
    data8: u8,
    data32: u32,
    bytes: [u8; 32],
}

const _: () = assert!(size_of::<Param>() == 80);

const METHOD: u32 = 2;
const READ_BYTES: u8 = 5;
const WRITE_BYTES: u8 = 6;
const GET_KEY_INFO: u8 = 9;
const NOT_OPEN: i32 = 0xE000_02CD_u32 as i32;

#[link(name = "IOKit", kind = "framework")]
unsafe extern "C" {
    fn IOServiceMatching(name: *const c_char) -> *mut c_void;
    fn IOServiceGetMatchingService(main_port: u32, matching: *mut c_void) -> u32;
    fn IOServiceOpen(service: u32, task: u32, kind: u32, connection: *mut u32) -> i32;
    fn IOServiceClose(connection: u32) -> i32;
    fn IOObjectRelease(object: u32) -> i32;
    fn IOConnectCallStructMethod(
        connection: u32,
        selector: u32,
        input: *const c_void,
        input_size: usize,
        output: *mut c_void,
        output_size: *mut usize,
    ) -> i32;
    static mach_task_self_: u32;
}

struct Connection {
    /// 0 while closed.
    port: u32,
    /// Key metadata never changes, so each key's extra lookup call is made once.
    infos: HashMap<u32, KeyInfo>,
}

impl Connection {
    fn open() -> Result<Self, i32> {
        const SERVICE: &CStr = c"AppleSMC";
        let mut port = 0;
        // SAFETY: the name is a valid C string, IOServiceGetMatchingService consumes the
        // matching dictionary, and the service is released exactly once.
        let result = unsafe {
            let service = IOServiceGetMatchingService(0, IOServiceMatching(SERVICE.as_ptr()));
            if service == 0 {
                return Err(NOT_OPEN);
            }
            let result = IOServiceOpen(service, mach_task_self_, 0, &mut port);
            IOObjectRelease(service);
            result
        };
        if result == 0 {
            Ok(Self {
                port,
                infos: HashMap::new(),
            })
        } else {
            Err(result)
        }
    }

    fn reopen(&mut self) -> bool {
        self.close();
        match Self::open() {
            Ok(mut fresh) => {
                // Move the port out; `fresh` then closes nothing.
                self.port = std::mem::take(&mut fresh.port);
                self.infos.clear();
                true
            }
            Err(_) => false,
        }
    }

    fn close(&mut self) {
        if self.port != 0 {
            // SAFETY: the port came from IOServiceOpen and is zeroed so it closes once.
            unsafe { IOServiceClose(self.port) };
            self.port = 0;
        }
    }

    fn call(&self, input: &Param) -> Result<Param, i32> {
        if self.port == 0 {
            return Err(NOT_OPEN);
        }
        let mut output = Param::default();
        let mut output_size = size_of::<Param>();
        // SAFETY: both pointers refer to live `Param`s of the sizes passed.
        let result = unsafe {
            IOConnectCallStructMethod(
                self.port,
                METHOD,
                std::ptr::from_ref(input).cast(),
                size_of::<Param>(),
                std::ptr::from_mut(&mut output).cast(),
                &mut output_size,
            )
        };
        match (result, output.result) {
            (0, 0) => Ok(output),
            (0, refused) => Err(0x10000 | i32::from(refused)),
            (failed, _) => Err(failed),
        }
    }

    fn read(&mut self, key: u32) -> Result<SmcValue, i32> {
        let key_info = match self.infos.get(&key) {
            Some(info) => *info,
            None => {
                let info = self
                    .call(&Param {
                        key,
                        data8: GET_KEY_INFO,
                        ..Param::default()
                    })?
                    .key_info;
                self.infos.insert(key, info);
                info
            }
        };
        let output = self.call(&Param {
            key,
            key_info,
            data8: READ_BYTES,
            ..Param::default()
        })?;
        let size = (key_info.data_size as usize).min(32);
        Ok(SmcValue::new(
            key_info.data_type.to_be_bytes(),
            &output.bytes[..size],
        ))
    }

    fn write(&mut self, key: u32, value: &SmcValue) -> Result<(), i32> {
        let key_info = KeyInfo {
            data_size: value.size as u32,
            data_type: u32::from_be_bytes(value.data_type),
            data_attributes: 0,
        };
        self.call(&Param {
            key,
            key_info,
            data8: WRITE_BYTES,
            bytes: value.bytes,
            ..Param::default()
        })
        .map(drop)
    }

    /// Reopens once and repeats the call when the connection itself is gone.
    /// Reads and fan writes are idempotent.
    fn reconnecting<T>(
        &mut self,
        mut call: impl FnMut(&mut Self) -> Result<T, i32>,
    ) -> Result<T, i32> {
        match call(self) {
            Err(code) if is_connection_lost(code) && self.reopen() => call(self),
            result => result,
        }
    }
}

impl Drop for Connection {
    fn drop(&mut self) {
        self.close();
    }
}

fn is_connection_lost(code: i32) -> bool {
    matches!(
        code as u32,
        0x1000_0003 // MACH_SEND_INVALID_DEST
        | 0x1000_0007 // MACH_SEND_INVALID_RIGHT
        | 0xFFFF_FECC // MIG_SERVER_DIED (-308)
        | 0xE000_02C0 // kIOReturnNoDevice
        | 0xE000_02CD // kIOReturnNotOpen
        | 0xE000_02D9 // kIOReturnNotAttached
        | 0xE000_02E8 // kIOReturnOffline
    )
}

fn key_code(key: &str) -> Result<u32, SmcError> {
    let bytes: [u8; 4] = key
        .as_bytes()
        .try_into()
        .map_err(|_| SmcError::InvalidValue(key.to_owned()))?;
    Ok(u32::from_be_bytes(bytes))
}

/// Read-only connection to the real SMC. Needs no privileges.
pub struct AppleSmc(Mutex<Connection>);

impl AppleSmc {
    pub fn open() -> Result<Self, SmcError> {
        Connection::open()
            .map(|c| Self(Mutex::new(c)))
            .map_err(SmcError::Unavailable)
    }

    fn lock(&self) -> MutexGuard<'_, Connection> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

impl SmcRead for AppleSmc {
    fn read(&self, key: &str) -> Result<SmcValue, SmcError> {
        let code = key_code(key)?;
        self.lock()
            .reconnecting(|c| c.read(code))
            .map_err(|error| SmcError::Operation(key.to_owned(), error))
    }
}

/// Connection to the real SMC that can change fan keys. The kernel also requires root.
pub struct WritableAppleSmc(AppleSmc);

impl WritableAppleSmc {
    pub fn open(_consent: FanWriteConsent) -> Result<Self, SmcError> {
        AppleSmc::open().map(Self)
    }
}

impl SmcRead for WritableAppleSmc {
    fn read(&self, key: &str) -> Result<SmcValue, SmcError> {
        self.0.read(key)
    }
}

impl SmcWrite for WritableAppleSmc {
    fn write(&self, key: &str, value: &SmcValue) -> Result<(), SmcError> {
        if !is_writable_key(key) {
            return Err(SmcError::InvalidValue(key.to_owned()));
        }
        let code = key_code(key)?;
        self.0
            .lock()
            .reconnecting(|c| c.write(code, value))
            .map_err(|error| SmcError::Operation(key.to_owned(), error))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_fan_keys_are_writable() {
        for key in ["F0Tg", "F7Tg", "F0Md", "F1md", "Ftst", "FS! "] {
            assert!(is_writable_key(key), "{key}");
        }
        for key in [
            "F0Mn", "F0Mx", "F0Ac", "FNum", "F8Tg", "Tp01", "CHTE", "F0Tgx", "",
        ] {
            assert!(!is_writable_key(key), "{key}");
        }
    }

    #[test]
    fn consent_needs_the_flag() {
        assert!(FanWriteConsent::from_flag(false).is_none());
    }

    #[test]
    fn recognises_a_lost_connection() {
        assert!(is_connection_lost(-308));
        assert!(is_connection_lost(NOT_OPEN));
        assert!(!is_connection_lost(KEY_NOT_FOUND));
    }

    #[test]
    fn new_contents_keep_the_type_and_size() {
        let value = SmcValue::new(*b"ui8 ", &[7]).with_bytes(&[1, 2, 3]);
        assert_eq!(value.bytes(), [1]);
        assert_eq!(&value.data_type, b"ui8 ");
    }
}
