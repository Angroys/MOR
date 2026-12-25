// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): Tests/FanBarHelperTests/FakeSMC.swift.

//! An in-memory SMC, for tests and `control --simulate`. Never touches hardware.

use std::collections::HashMap;
use std::sync::{Mutex, MutexGuard, PoisonError};

use crate::smc::{KEY_NOT_FOUND, SmcError, SmcRead, SmcValue, SmcWrite, is_writable_key};

/// Ways in which real SMCs are known to misbehave.
#[derive(Default)]
pub struct Quirks {
    pub rejects_manual: bool,
    pub manual_needs_unlock: bool,
    pub automatic_needs_lock: bool,
    pub fail_writes: HashMap<String, i32>,
    /// This many reads fail for keys whose last two letters appear in `fail_reads_of`.
    pub fail_next_reads: usize,
    pub fail_reads_of: String,
}

#[derive(Default)]
struct State {
    keys: HashMap<String, SmcValue>,
    writes: Vec<(String, Vec<u8>)>,
    quirks: Quirks,
}

pub struct SimSmc(Mutex<State>);

impl SimSmc {
    /// Two fans, `F0md` mode keys, the `Ftst` unlock key and a 62 °C processor.
    pub fn apple_silicon() -> Self {
        let smc = Self::with_fans(
            &[(1500.0, 1200.0, 6000.0), (1600.0, 1300.0, 6500.0)],
            float32,
        );
        for key in ["F0md", "F1md", "Ftst"] {
            smc.insert(key, SmcValue::new(*b"ui8 ", &[0]));
        }
        smc.insert("Tp01", float32(62.0));
        smc
    }

    fn with_fans(fans: &[(f32, f32, f32)], encode: fn(f32) -> SmcValue) -> Self {
        let smc = Self(Mutex::default());
        smc.insert("FNum", SmcValue::new(*b"ui8 ", &[fans.len() as u8]));
        for (i, &(actual, minimum, maximum)) in fans.iter().enumerate() {
            for (name, rpm) in [
                ("Ac", actual),
                ("Tg", 0.0),
                ("Mn", minimum),
                ("Mx", maximum),
            ] {
                smc.insert(&format!("F{i}{name}"), encode(rpm));
            }
        }
        smc
    }

    fn insert(&self, key: &str, value: SmcValue) {
        self.state().keys.insert(key.to_owned(), value);
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

fn float32(value: f32) -> SmcValue {
    SmcValue::new(*b"flt ", &value.to_le_bytes())
}

impl SmcRead for SimSmc {
    fn read(&self, key: &str) -> Result<SmcValue, SmcError> {
        let mut state = self.state();
        let quirks = &mut state.quirks;
        if quirks.fail_next_reads > 0
            && key
                .get(2..)
                .is_some_and(|k| quirks.fail_reads_of.contains(k))
        {
            quirks.fail_next_reads -= 1;
            return Err(SmcError::Operation(key.to_owned(), -1));
        }
        state
            .keys
            .get(key)
            .copied()
            .ok_or_else(|| SmcError::Operation(key.to_owned(), KEY_NOT_FOUND))
    }
}

impl SmcWrite for SimSmc {
    fn write(&self, key: &str, value: &SmcValue) -> Result<(), SmcError> {
        assert!(is_writable_key(key), "{key} must never be written");
        let refuse = |code| Err(SmcError::Operation(key.to_owned(), code));
        let mut state = self.state();
        let bytes = value.bytes().to_vec();
        state.writes.push((key.to_owned(), bytes.clone()));
        if let Some(code) = state.quirks.fail_writes.get(key) {
            return refuse(*code);
        }
        let unlocked = state.keys.get("Ftst").is_some_and(|v| v.bytes() == [1]);
        if key.ends_with("md") || key.ends_with("Md") {
            let quirks = &state.quirks;
            let refused = match bytes[..] {
                [1] => quirks.rejects_manual || (quirks.manual_needs_unlock && !unlocked),
                _ => quirks.automatic_needs_lock && unlocked,
            };
            if refused {
                return refuse(0x10082);
            }
        }
        state.keys.insert(key.to_owned(), *value);
        Ok(())
    }
}

#[cfg(test)]
impl SimSmc {
    pub fn uppercase_mode() -> Self {
        let smc = Self::with_fans(&[(1500.0, 1200.0, 6000.0)], float32);
        smc.insert("F0Md", SmcValue::new(*b"ui8 ", &[0]));
        smc
    }

    /// An older Intel Mac: big-endian fixed point speeds and one `FS! ` bit mask.
    pub fn intel() -> Self {
        let fpe2 = |rpm: f32| SmcValue::new(*b"fpe2", &((rpm * 4.0) as u16).to_be_bytes());
        let smc = Self::with_fans(&[(1800.0, 1200.0, 5500.0), (1700.0, 1000.0, 5000.0)], fpe2);
        smc.insert("FS! ", SmcValue::new(*b"ui16", &[0, 0]));
        smc
    }

    pub fn without_mode_key() -> Self {
        Self::with_fans(&[(1500.0, 1200.0, 6000.0)], float32)
    }

    pub fn fanless() -> Self {
        Self::with_fans(&[], float32)
    }

    pub fn empty() -> Self {
        Self(Mutex::default())
    }

    pub fn set(&self, key: &str, bytes: &[u8]) {
        let kind = if bytes.len() == 4 { *b"flt " } else { *b"ui8 " };
        self.insert(key, SmcValue::new(kind, bytes));
    }

    pub fn bytes(&self, key: &str) -> Vec<u8> {
        self.state().keys[key].bytes().to_vec()
    }

    pub fn rpm(&self, key: &str) -> f32 {
        match self.bytes(key)[..] {
            [a, b, c, d] => f32::from_le_bytes([a, b, c, d]),
            [a, b] => f32::from(u16::from_be_bytes([a, b])) / 4.0,
            _ => panic!("{key} is not a speed"),
        }
    }

    pub fn writes(&self) -> Vec<(String, Vec<u8>)> {
        self.state().writes.clone()
    }

    pub fn quirks(&self) -> QuirksGuard<'_> {
        QuirksGuard(self.state())
    }
}

#[cfg(test)]
pub struct QuirksGuard<'a>(MutexGuard<'a, State>);

#[cfg(test)]
impl std::ops::Deref for QuirksGuard<'_> {
    type Target = Quirks;
    fn deref(&self) -> &Quirks {
        &self.0.quirks
    }
}

#[cfg(test)]
impl std::ops::DerefMut for QuirksGuard<'_> {
    fn deref_mut(&mut self) -> &mut Quirks {
        &mut self.0.quirks
    }
}
