// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): Sources/FanBarHelper/SMCFanDriver.swift.
// The mode probing, Float32 encoding and Ftst unlock sequence come from the MIT-licensed
// macos-smc-fan by Alexander Goodkind; see THIRD_PARTY_NOTICES.md.

//! Fan reading and fan control, independent of real hardware.

use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};

use crate::smc::{SmcError, SmcRead, SmcValue, SmcWrite};

const FORCE_MASK: &str = "FS! ";
const FORCE_TEST: &str = "Ftst";

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Fan {
    pub index: usize,
    pub actual: f32,
    pub minimum: f32,
    pub maximum: f32,
}

/// How a Mac switches a fan between macOS and manual control.
#[derive(Clone, Copy, Debug, PartialEq)]
enum ModeControl {
    /// One byte per fan: `F0md` on newer Apple silicon, `F0Md` elsewhere.
    PerFan { lowercase: bool },
    /// Older Intel Macs: bit N of `FS! ` forces fan N to manual.
    ForceMask,
}

impl ModeControl {
    const PER_FAN: [Self; 2] = [
        Self::PerFan { lowercase: true },
        Self::PerFan { lowercase: false },
    ];

    fn key(self, fan: usize) -> String {
        match self {
            Self::PerFan { lowercase: true } => format!("F{fan}md"),
            Self::PerFan { lowercase: false } => format!("F{fan}Md"),
            Self::ForceMask => FORCE_MASK.to_owned(),
        }
    }
}

fn decode_rpm(key: &str, value: &SmcValue) -> Result<f32, SmcError> {
    let rpm = match *value.bytes() {
        [a, b, c, d] => f32::from_le_bytes([a, b, c, d]),
        [a, b] => f32::from(u16::from_be_bytes([a, b])) / 4.0,
        _ => f32::NAN,
    };
    if rpm.is_finite() && (0.0..=100_000.0).contains(&rpm) {
        Ok(rpm)
    } else {
        Err(SmcError::InvalidValue(key.to_owned()))
    }
}

fn read_rpm(smc: &(impl SmcRead + ?Sized), key: &str) -> Result<f32, SmcError> {
    decode_rpm(key, &smc.read(key)?)
}

/// 0 on a Mac without fans, whether its SMC says so or lacks the key.
pub fn fan_count(smc: &(impl SmcRead + ?Sized)) -> Result<usize, SmcError> {
    let value = match smc.read("FNum") {
        Err(error) if error.is_key_not_found() => return Ok(0),
        result => result?,
    };
    match value.bytes().first() {
        Some(&count) if count <= 8 => Ok(count.into()),
        _ => Err(SmcError::InvalidValue("FNum".into())),
    }
}

pub fn read_fans(smc: &(impl SmcRead + ?Sized)) -> Result<Vec<Fan>, SmcError> {
    (0..fan_count(smc)?)
        .map(|index| {
            Ok(Fan {
                index,
                actual: read_actual(smc, index)?,
                minimum: read_rpm(smc, &format!("F{index}Mn"))?,
                maximum: read_rpm(smc, &format!("F{index}Mx"))?,
            })
        })
        .collect()
}

pub fn read_actual(smc: &(impl SmcRead + ?Sized), fan: usize) -> Result<f32, SmcError> {
    read_rpm(smc, &format!("F{fan}Ac"))
}

/// Brings any requested speed inside the limits the SMC reports for this fan. Refuses
/// when the request or the limits make no sense.
pub fn clamp_rpm(requested: f32, fan: &Fan) -> Result<f32, SmcError> {
    let limits_are_sane = fan.minimum >= 0.0
        && fan.maximum > 0.0
        && fan.minimum <= fan.maximum
        && fan.maximum <= 16_383.0;
    if !requested.is_finite() || requested < 0.0 || !limits_are_sane {
        return Err(SmcError::InvalidValue(format!(
            "the speed of fan {}",
            fan.index + 1
        )));
    }
    Ok(requested.round().clamp(fan.minimum, fan.maximum))
}

/// A share of the fan's maximum, inside its limits. The original stops the fan at 0 %;
/// this port keeps it at its minimum instead.
pub fn target_rpm(fraction: f32, fan: &Fan) -> Result<f32, SmcError> {
    if !(0.0..=1.0).contains(&fraction) {
        return Err(SmcError::InvalidValue("the cooling fraction".into()));
    }
    clamp_rpm(fan.maximum * fraction, fan)
}

/// How long to wait for `Ftst` to unlock a fan's mode key.
#[derive(Clone, Copy)]
pub struct UnlockTiming {
    pub settle: Duration,
    pub deadline: Duration,
    pub poll: Duration,
}

impl UnlockTiming {
    pub const HARDWARE: Self = Self {
        settle: Duration::from_millis(500),
        deadline: Duration::from_secs(30),
        poll: Duration::from_millis(100),
    };
}

/// Sleeps for the given time; returns true if control must stop now.
pub type Wait = Box<dyn Fn(Duration) -> bool + Send>;

/// Takes fans over and hands them back. Dropping it hands them back too.
pub struct FanDriver {
    smc: Arc<dyn SmcWrite>,
    timing: UnlockTiming,
    wait: Wait,
    /// Kept once found. A failed probe runs again on the next request.
    mode: Option<ModeControl>,
    /// Set before the first write that takes control, cleared after a clean hand-back.
    holding: bool,
}

impl FanDriver {
    pub fn new(smc: Arc<dyn SmcWrite>, timing: UnlockTiming, wait: Wait) -> Self {
        Self {
            smc,
            timing,
            wait,
            mode: None,
            holding: false,
        }
    }

    pub fn fans(&self) -> Result<Vec<Fan>, SmcError> {
        read_fans(&*self.smc)
    }

    pub fn is_holding(&self) -> bool {
        self.holding
    }

    /// `None` only when the SMC said that every mode key is missing. Any other failure is
    /// an error, so one slow answer is never taken for a permanent limit.
    fn mode_control(&mut self) -> Result<Option<ModeControl>, SmcError> {
        if self.mode.is_some() {
            return Ok(self.mode);
        }
        let mut unanswered = None;
        for mode in [
            ModeControl::PER_FAN[0],
            ModeControl::PER_FAN[1],
            ModeControl::ForceMask,
        ] {
            match self.smc.read(&mode.key(0)) {
                Ok(_) => {
                    self.mode = Some(mode);
                    return Ok(self.mode);
                }
                Err(error) if error.is_key_not_found() => {}
                Err(error) => unanswered = unanswered.or(Some(error)),
            }
        }
        unanswered.map_or(Ok(None), Err)
    }

    fn has_force_test(&self) -> bool {
        self.smc.read(FORCE_TEST).is_ok()
    }

    /// Whether every fan is still under manual control.
    pub fn all_manual(&mut self) -> Result<bool, SmcError> {
        let Some(mode) = self.mode_control()? else {
            return Ok(false);
        };
        for fan in 0..fan_count(&*self.smc)? {
            let manual = match mode {
                ModeControl::PerFan { .. } => {
                    self.smc.read(&mode.key(fan))?.bytes().first() == Some(&1)
                }
                ModeControl::ForceMask => self.force_mask()? & (1 << fan) != 0,
            };
            if !manual {
                return Ok(false);
            }
        }
        Ok(true)
    }

    pub fn set_rpm(&mut self, rpm: f32) -> Result<Vec<(Fan, f32)>, SmcError> {
        self.set_fans(|fan| clamp_rpm(rpm, fan))
    }

    pub fn set_fraction(&mut self, fraction: f32) -> Result<Vec<(Fan, f32)>, SmcError> {
        self.set_fans(|fan| target_rpm(fraction, fan))
    }

    fn set_fans(
        &mut self,
        target: impl Fn(&Fan) -> Result<f32, SmcError>,
    ) -> Result<Vec<(Fan, f32)>, SmcError> {
        // Work out and check every target before the first write.
        let targets = self
            .fans()?
            .into_iter()
            .map(|fan| target(&fan).map(|rpm| (fan, rpm)))
            .collect::<Result<Vec<_>, _>>()?;
        if targets.is_empty() {
            return Err(SmcError::InvalidValue("FNum".into()));
        }
        let mode = self.mode_control()?.ok_or(SmcError::ModeKeyMissing)?;
        self.holding = true;
        let result = targets.iter().try_for_each(|(fan, rpm)| {
            self.enable_manual(mode, fan.index)?;
            self.write_rpm(&format!("F{}Tg", fan.index), *rpm)
        });
        if let Err(error) = result {
            // Never leave some fans manual and others not. If this fails, `holding` stays
            // set and the hand-back is tried again later.
            let _ = self.restore_automatic();
            return Err(error);
        }
        Ok(targets)
    }

    fn enable_manual(&self, mode: ModeControl, fan: usize) -> Result<(), SmcError> {
        let key = mode.key(fan);
        if mode == ModeControl::ForceMask {
            let mask = self.force_mask()? | (1 << fan);
            return self.write_bytes(&key, &mask.to_be_bytes());
        }
        let Err(refused) = self.write_bytes(&key, &[1]) else {
            return Ok(());
        };
        if !self.has_force_test() {
            return Err(refused);
        }
        self.write_bytes(FORCE_TEST, &[1])?;
        if (self.wait)(self.timing.settle) {
            return Err(SmcError::Interrupted);
        }
        let deadline = Instant::now() + self.timing.deadline;
        while Instant::now() < deadline {
            if self.write_bytes(&key, &[1]).is_ok() {
                return Ok(());
            }
            if (self.wait)(self.timing.poll) {
                return Err(SmcError::Interrupted);
            }
        }
        Err(SmcError::UnlockTimeout(fan))
    }

    /// Hands every fan back to macOS. Carries on past failures and returns the first.
    pub fn restore_automatic(&mut self) -> Result<(), SmcError> {
        let count = fan_count(&*self.smc)?;
        if count == 0 {
            self.holding = false;
            return Ok(());
        }
        let mut first_error = None;
        let mut note = |result: Result<(), SmcError>| {
            if let Err(error) = result {
                first_error.get_or_insert(error);
            }
        };

        // When the probe fails, try every key the mode could live in. The ones this Mac
        // lacks fail harmlessly and are not reported.
        let (modes, guessed) = match self.mode_control() {
            Ok(mode) => (mode.into_iter().collect::<Vec<_>>(), false),
            Err(error) => {
                note(Err(error));
                let [lower, upper] = ModeControl::PER_FAN;
                (vec![lower, upper, ModeControl::ForceMask], true)
            }
        };

        // Fans that refuse automatic mode keep their target until Ftst is cleared.
        let mut refused = Vec::new();
        for fan in 0..count {
            let mut refusal = None;
            for mode in modes.iter().filter(|m| **m != ModeControl::ForceMask) {
                if let Err(error) = self.write_bytes(&mode.key(fan), &[0]) {
                    refusal = Some(error);
                }
            }
            match refusal {
                Some(error) if !guessed => refused.push((fan, error)),
                _ => note(self.write_rpm(&format!("F{fan}Tg"), 0.0)),
            }
        }
        if modes.contains(&ModeControl::ForceMask) {
            let result = self.write_bytes(FORCE_MASK, &[0, 0]);
            if !guessed {
                note(result);
            }
        }
        if self.has_force_test() {
            note(self.write_bytes(FORCE_TEST, &[0]));
        }
        if let (false, Some(mode)) = (refused.is_empty(), modes.first()) {
            note(self.hand_back_refused(&refused, *mode));
        }
        match first_error {
            Some(error) => Err(error),
            None => {
                self.holding = false;
                Ok(())
            }
        }
    }

    /// Some SMCs refuse automatic mode while `Ftst` is set. Once it is cleared, macOS may
    /// already hold the fan (mode 0 or 3) or the write goes through. A fan that still
    /// refuses is held at its minimum, never at 0, which would keep it stopped however
    /// hot the Mac gets.
    fn hand_back_refused(
        &self,
        refused: &[(usize, SmcError)],
        mode: ModeControl,
    ) -> Result<(), SmcError> {
        thread::sleep(self.timing.settle);
        let mut result = Ok(());
        for (fan, error) in refused {
            let key = mode.key(*fan);
            let target = format!("F{fan}Tg");
            let current = self
                .smc
                .read(&key)
                .ok()
                .and_then(|v| v.bytes().first().copied());
            if matches!(current, Some(0 | 3)) || self.write_bytes(&key, &[0]).is_ok() {
                let _ = self.write_rpm(&target, 0.0);
                continue;
            }
            if let Ok(minimum) = read_rpm(&*self.smc, &format!("F{fan}Mn")) {
                let _ = self.write_rpm(&target, minimum);
            }
            if result.is_ok() {
                result = Err(error.clone());
            }
        }
        result
    }

    fn force_mask(&self) -> Result<u16, SmcError> {
        Ok(match *self.smc.read(FORCE_MASK)?.bytes() {
            [high, low, ..] => u16::from_be_bytes([high, low]),
            [low] => low.into(),
            [] => 0,
        })
    }

    fn write_rpm(&self, key: &str, rpm: f32) -> Result<(), SmcError> {
        let invalid = || SmcError::InvalidValue(key.to_owned());
        if !(0.0..=16_383.0).contains(&rpm) {
            return Err(invalid());
        }
        let current = self.smc.read(key)?;
        let value = match current.bytes().len() {
            4 => current.with_bytes(&rpm.to_le_bytes()),
            2 => current.with_bytes(&((rpm * 4.0) as u16).to_be_bytes()),
            _ => return Err(invalid()),
        };
        self.smc.write(key, &value)
    }

    fn write_bytes(&self, key: &str, bytes: &[u8]) -> Result<(), SmcError> {
        let current = self.smc.read(key)?;
        self.smc.write(key, &current.with_bytes(bytes))
    }
}

impl Drop for FanDriver {
    fn drop(&mut self) {
        // Covers early returns and panics. A driver that never took control writes nothing.
        if self.holding {
            let _ = self.restore_automatic();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::SimSmc;

    const BAD_COMMAND: i32 = 0x10082;

    fn driver(smc: &Arc<SimSmc>) -> FanDriver {
        let timing = UnlockTiming {
            settle: Duration::ZERO,
            deadline: Duration::from_millis(30),
            poll: Duration::from_millis(2),
        };
        let wait = |duration| {
            thread::sleep(duration);
            false
        };
        FanDriver::new(smc.clone(), timing, Box::new(wait))
    }

    fn fan(minimum: f32, maximum: f32) -> Fan {
        Fan {
            index: 0,
            actual: 0.0,
            minimum,
            maximum,
        }
    }

    #[test]
    fn speeds_stay_inside_the_reported_limits() {
        let fan = fan(1200.0, 6000.0);
        assert_eq!(clamp_rpm(99_999.0, &fan), Ok(6000.0));
        assert_eq!(clamp_rpm(10.0, &fan), Ok(1200.0));
        assert_eq!(clamp_rpm(0.0, &fan), Ok(1200.0));
        assert_eq!(target_rpm(0.5, &fan), Ok(3000.0));
        assert_eq!(target_rpm(0.0, &fan), Ok(1200.0));
        assert_eq!(target_rpm(1.0, &fan), Ok(6000.0));
    }

    #[test]
    fn nonsense_requests_and_limits_are_refused() {
        let good = fan(1200.0, 6000.0);
        for rpm in [f32::NAN, f32::INFINITY, -1.0] {
            assert!(clamp_rpm(rpm, &good).is_err(), "{rpm}");
        }
        for fraction in [f32::NAN, f32::INFINITY, -0.01, 1.01] {
            assert!(target_rpm(fraction, &good).is_err(), "{fraction}");
        }
        for (min, max) in [
            (6000.0, 1200.0),
            (f32::NAN, 6000.0),
            (0.0, 0.0),
            (0.0, f32::NAN),
            (0.0, 50_000.0),
        ] {
            assert!(clamp_rpm(3000.0, &fan(min, max)).is_err(), "{min}..{max}");
        }
    }

    #[test]
    fn reads_both_encodings() {
        assert_eq!(
            read_fans(&SimSmc::apple_silicon()).unwrap()[1].maximum,
            6500.0
        );
        assert_eq!(read_fans(&SimSmc::intel()).unwrap()[0].actual, 1800.0);
    }

    #[test]
    fn a_mac_without_fans_is_not_an_error_but_cannot_be_controlled() {
        for smc in [SimSmc::fanless(), SimSmc::empty()] {
            let smc = Arc::new(smc);
            assert_eq!(read_fans(&*smc), Ok(vec![]));
            assert!(driver(&smc).set_fraction(0.5).is_err());
            assert_eq!(driver(&smc).restore_automatic(), Ok(()));
            assert!(smc.writes().is_empty());
        }
    }

    #[test]
    fn an_implausible_fan_count_is_refused() {
        let smc = Arc::new(SimSmc::apple_silicon());
        smc.set("FNum", &[9]);
        assert!(driver(&smc).fans().is_err());
        assert!(driver(&smc).set_rpm(3000.0).is_err());
        assert!(smc.writes().is_empty());
    }

    #[test]
    fn writes_are_clamped_per_fan() {
        let smc = Arc::new(SimSmc::apple_silicon());
        let mut driver = driver(&smc);
        driver.set_rpm(99_999.0).unwrap();
        assert_eq!((smc.rpm("F0Tg"), smc.rpm("F1Tg")), (6000.0, 6500.0));
        assert_eq!((smc.bytes("F0md"), smc.bytes("F1md")), (vec![1], vec![1]));
        assert_eq!(driver.all_manual(), Ok(true));
        driver.set_rpm(10.0).unwrap();
        assert_eq!((smc.rpm("F0Tg"), smc.rpm("F1Tg")), (1200.0, 1300.0));
    }

    #[test]
    fn invalid_requests_write_nothing() {
        let smc = Arc::new(SimSmc::apple_silicon());
        let mut driver = driver(&smc);
        assert!(driver.set_fraction(1.01).is_err());
        assert!(driver.set_rpm(f32::NAN).is_err());
        // One fan with broken limits stops the whole request.
        smc.set("F1Mx", &f32::NAN.to_le_bytes());
        assert!(driver.set_rpm(3000.0).is_err());
        drop(driver);
        assert!(smc.writes().is_empty());
    }

    #[test]
    fn dropping_the_driver_restores_automatic_mode() {
        let smc = Arc::new(SimSmc::apple_silicon());
        let mut held = driver(&smc);
        held.set_rpm(3000.0).unwrap();
        drop(held);
        assert_eq!((smc.bytes("F0md"), smc.bytes("F1md")), (vec![0], vec![0]));
        assert_eq!(smc.rpm("F0Tg"), 0.0);
    }

    #[test]
    fn a_panic_restores_automatic_mode() {
        let smc = Arc::new(SimSmc::apple_silicon());
        let mut held = driver(&smc);
        held.set_rpm(3000.0).unwrap();
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(move || {
            let _held = held;
            panic!("expected by this test");
        }));
        assert!(result.is_err());
        assert_eq!(smc.bytes("F0md"), [0]);
    }

    #[test]
    fn uppercase_mode_key_and_force_mask_work() {
        let smc = Arc::new(SimSmc::uppercase_mode());
        let mut upper = driver(&smc);
        upper.set_rpm(3000.0).unwrap();
        assert_eq!(smc.bytes("F0Md"), [1]);

        let smc = Arc::new(SimSmc::intel());
        let mut intel = driver(&smc);
        intel.set_rpm(1500.0).unwrap();
        assert_eq!(smc.bytes("F0Tg"), [0x17, 0x70]);
        assert_eq!(smc.bytes("FS! "), [0, 0b11]);
        intel.restore_automatic().unwrap();
        assert_eq!(smc.bytes("FS! "), [0, 0]);
    }

    #[test]
    fn the_unlock_key_is_used_and_cleared() {
        let smc = Arc::new(SimSmc::apple_silicon());
        smc.quirks().manual_needs_unlock = true;
        let mut driver = driver(&smc);
        driver.set_rpm(3000.0).unwrap();
        assert_eq!((smc.bytes("Ftst"), smc.rpm("F0Tg")), (vec![1], 3000.0));
        driver.restore_automatic().unwrap();
        assert_eq!((smc.bytes("Ftst"), smc.bytes("F0md")), (vec![0], vec![0]));
    }

    #[test]
    fn an_unlock_that_times_out_or_is_interrupted_rolls_back() {
        let smc = Arc::new(SimSmc::apple_silicon());
        smc.quirks().rejects_manual = true;
        assert_eq!(
            driver(&smc).set_rpm(3000.0),
            Err(SmcError::UnlockTimeout(0))
        );
        assert_eq!(smc.bytes("Ftst"), [0]);

        let mut stopped = driver(&smc);
        stopped.wait = Box::new(|_| true);
        assert_eq!(stopped.set_rpm(3000.0), Err(SmcError::Interrupted));
        assert_eq!(smc.bytes("Ftst"), [0]);
        assert!(!stopped.is_holding());
    }

    #[test]
    fn a_partial_failure_rolls_every_fan_back() {
        let smc = Arc::new(SimSmc::apple_silicon());
        smc.quirks().fail_writes.insert("F1Tg".into(), -5);
        assert_eq!(
            driver(&smc).set_fraction(0.5),
            Err(SmcError::Operation("F1Tg".into(), -5))
        );
        assert_eq!((smc.bytes("F0md"), smc.bytes("F1md")), (vec![0], vec![0]));
        assert_eq!(smc.rpm("F0Tg"), 0.0);
    }

    #[test]
    fn a_missing_mode_key_refuses_control() {
        let smc = Arc::new(SimSmc::without_mode_key());
        assert_eq!(driver(&smc).set_rpm(3000.0), Err(SmcError::ModeKeyMissing));
        assert!(smc.writes().is_empty());
    }

    fn manual() -> Arc<SimSmc> {
        let smc = Arc::new(SimSmc::apple_silicon());
        for (key, bytes) in [("F0md", [1]), ("F1md", [1]), ("Ftst", [1])] {
            smc.set(key, &bytes);
        }
        smc.set("F0Tg", &4000_f32.to_le_bytes());
        smc
    }

    #[test]
    fn restore_retries_after_clearing_the_unlock_key() {
        let smc = manual();
        smc.quirks().automatic_needs_lock = true;
        assert_eq!(driver(&smc).restore_automatic(), Ok(()));
        assert_eq!((smc.bytes("F0md"), smc.rpm("F0Tg")), (vec![0], 0.0));
    }

    #[test]
    fn a_fan_stuck_in_manual_mode_is_held_at_its_minimum() {
        let smc = manual();
        smc.quirks().fail_writes.insert("F0md".into(), BAD_COMMAND);
        assert_eq!(
            driver(&smc).restore_automatic(),
            Err(SmcError::Operation("F0md".into(), BAD_COMMAND))
        );
        assert_eq!(smc.rpm("F0Tg"), 1200.0);
        assert_eq!((smc.bytes("F1md"), smc.bytes("Ftst")), (vec![0], vec![0]));
    }

    #[test]
    fn restore_accepts_fans_that_macos_already_holds() {
        let smc = manual();
        for key in ["F0md", "F1md"] {
            smc.set(key, &[3]);
            smc.quirks().fail_writes.insert(key.into(), BAD_COMMAND);
        }
        assert_eq!(driver(&smc).restore_automatic(), Ok(()));
        assert_eq!(smc.rpm("F0Tg"), 0.0);
    }

    #[test]
    fn restore_tries_every_mode_key_when_the_probe_fails() {
        let smc = manual();
        // Slow to answer once per candidate key, then fine.
        smc.quirks().fail_next_reads = 3;
        smc.quirks().fail_reads_of = "md Md ! ".into();
        let result = driver(&smc).restore_automatic();
        assert!(result.is_err(), "the failed probe is still reported");
        assert_eq!((smc.bytes("F0md"), smc.bytes("F1md")), (vec![0], vec![0]));
    }
}
