// SPDX-License-Identifier: GPL-3.0-only
// The control rules are ported from FanBar (Copyright 2024-2026 Jarin He):
// Sources/FanBar/FanController.swift and Sources/FanBarHelper/FanBarHelperService.swift.

//! The control loop: apply a plan, watch for trouble, and always hand the fans back.

use std::io::Write;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::thread;
use std::time::Duration;

use crate::curve::Curve;
use crate::driver::{Fan, FanDriver, UnlockTiming};
use crate::power;
use crate::sensors::{SensorReader, Temperatures};
use crate::smc::{SmcError, SmcWrite};
use crate::stop::Stop;

/// The curve's step limit is per update, so this matches the original's two seconds.
const TICK: Duration = Duration::from_secs(2);
/// Sensors of an idle block drop out briefly. After about 30 seconds without any
/// temperature the fans go back to macOS.
const MAX_MISSING: u32 = 15;

pub enum Plan {
    Curve(Curve),
    Fixed(f32),
}

struct Controller {
    plan: Plan,
    applied: Option<f32>,
    started: bool,
    missing: u32,
}

impl Controller {
    fn new(plan: Plan) -> Self {
        Self {
            plan,
            applied: None,
            started: false,
            missing: 0,
        }
    }

    /// One update. Returns a line to show if the fans were changed.
    fn step(
        &mut self,
        driver: &mut FanDriver,
        read: impl FnOnce() -> Temperatures,
    ) -> Result<Option<String>, String> {
        if !driver.is_holding() {
            // First run, or handed back for sleep: start again from the curve's own value.
            self.applied = None;
        } else if !driver.all_manual().map_err(|e| e.to_string())? {
            return Err("macOS or another program took the fans back".into());
        }
        let (result, reason) = match &self.plan {
            Plan::Fixed(rpm) => {
                if self.applied.is_some() {
                    return Ok(None);
                }
                self.applied = Some(*rpm);
                (driver.set_rpm(*rpm), format!("fixed {rpm:.0} rpm"))
            }
            Plan::Curve(curve) => {
                let Some(celsius) = read().chip() else {
                    self.missing += 1;
                    if !self.started || self.missing >= MAX_MISSING {
                        return Err("no CPU or GPU temperature is available".into());
                    }
                    return Ok(None);
                };
                self.missing = 0;
                let target = curve.next_fraction(celsius, self.applied);
                if !curve.should_apply(target, self.applied) {
                    return Ok(None);
                }
                self.applied = Some(target);
                (
                    driver.set_fraction(target),
                    format!("{celsius:.0} °C, {:.0} %", target * 100.0),
                )
            }
        };
        match result {
            Ok(targets) => {
                self.started = true;
                Ok(Some(format!("{reason}: {}", describe(&targets))))
            }
            // A signal or sleep arrived; the loop finds out which.
            Err(SmcError::Interrupted) => Ok(None),
            Err(error) => Err(error.to_string()),
        }
    }
}

fn describe(targets: &[(Fan, f32)]) -> String {
    let fans: Vec<_> = targets
        .iter()
        .map(|(fan, rpm)| format!("fan {} -> {rpm:.0} rpm", fan.index + 1))
        .collect();
    fans.join(", ")
}

/// Unlike `println!`, never panics when the terminal is gone.
fn say(line: &str) {
    let _ = writeln!(std::io::stdout(), "{line}");
}

fn lock(driver: &Mutex<FanDriver>) -> MutexGuard<'_, FanDriver> {
    driver.lock().unwrap_or_else(PoisonError::into_inner)
}

fn hand_back(driver: &mut FanDriver) -> Result<(), String> {
    if !driver.is_holding() {
        return Ok(());
    }
    let mut result = driver.restore_automatic();
    for _ in 0..3 {
        if result.is_ok() {
            break;
        }
        thread::sleep(Duration::from_millis(500));
        result = driver.restore_automatic();
    }
    match result {
        Ok(()) => {
            say("fans handed back to macOS");
            Ok(())
        }
        Err(error) => Err(format!(
            "COULD NOT HAND THE FANS BACK: {error}. Run `mor-fanbar restore`, or restart the Mac"
        )),
    }
}

/// Hands the fans back even if the loop panics. The power thread shares the driver, so the
/// driver's own `Drop` would not run then.
struct HandBackOnDrop(Arc<Mutex<FanDriver>>);

impl Drop for HandBackOnDrop {
    fn drop(&mut self) {
        if let Err(error) = hand_back(&mut lock(&self.0)) {
            say(&error);
        }
    }
}

/// Runs until a signal or an error, then restores automatic mode.
pub fn run(smc: Arc<dyn SmcWrite>, use_hid: bool, plan: Plan) -> Result<(), String> {
    // Before the first write: from here on signals only end the loop below.
    let stop = Arc::new(Stop::install().map_err(|e| format!("cannot handle signals: {e}"))?);
    let waiter = stop.clone();
    let wait = move |duration| waiter.wait(duration) || waiter.is_asleep();
    let driver = Arc::new(Mutex::new(FanDriver::new(
        smc.clone(),
        UnlockTiming::HARDWARE,
        Box::new(wait),
    )));

    let _guard = HandBackOnDrop(driver.clone());

    let (sleeper, sleeping_driver) = (stop.clone(), driver.clone());
    power::watch(move |asleep| {
        // Set first: it interrupts an unlock that holds the driver.
        sleeper.set_asleep(asleep);
        if asleep && let Err(error) = hand_back(&mut lock(&sleeping_driver)) {
            say(&error);
        }
    })?;

    let mut sensors = SensorReader::new(smc, use_hid);
    let mut controller = Controller::new(plan);
    let outcome = loop {
        {
            let mut driver = lock(&driver);
            if !stop.is_asleep() {
                match controller.step(&mut driver, || sensors.read_chip()) {
                    Ok(Some(line)) => say(&line),
                    Ok(None) => {}
                    Err(error) => break Err(error),
                }
            }
        }
        if stop.wait(TICK) {
            break Ok(());
        }
    };
    let restored = hand_back(&mut lock(&driver));
    outcome
        .and(restored.clone())
        .map_err(|error| match restored {
            Err(restore) if restore != error => format!("{error}. {restore}"),
            _ => error,
        })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::curve::Preset;
    use crate::sim::SimSmc;

    fn setup(plan: Plan) -> (Arc<SimSmc>, FanDriver, Controller) {
        let smc = Arc::new(SimSmc::apple_silicon());
        let driver = FanDriver::new(smc.clone(), UnlockTiming::HARDWARE, Box::new(|_| true));
        (smc, driver, Controller::new(plan))
    }

    fn at(celsius: f64) -> Temperatures {
        Temperatures {
            cpu: Some(celsius),
            ..Temperatures::default()
        }
    }

    #[test]
    fn follows_the_curve_and_skips_needless_writes() {
        let (smc, mut driver, mut controller) = setup(Plan::Curve(Preset::Extreme.curve()));
        controller.step(&mut driver, || at(60.0)).unwrap().unwrap();
        assert_eq!(smc.rpm("F0Tg"), 4200.0);
        let writes = smc.writes().len();
        assert_eq!(controller.step(&mut driver, || at(60.0)), Ok(None));
        assert_eq!(smc.writes().len(), writes);
        // Rate limited: 70 % may only rise to 75 %.
        controller.step(&mut driver, || at(95.0)).unwrap().unwrap();
        assert_eq!(smc.rpm("F0Tg"), 4500.0);
    }

    #[test]
    fn a_cold_mac_gets_the_minimum_speed_not_zero() {
        let (smc, mut driver, mut controller) = setup(Plan::Curve(Preset::Silent.curve()));
        controller.step(&mut driver, || at(30.0)).unwrap().unwrap();
        assert_eq!((smc.rpm("F0Tg"), smc.rpm("F1Tg")), (1200.0, 1300.0));
    }

    #[test]
    fn never_starts_without_a_temperature() {
        let (smc, mut driver, mut controller) = setup(Plan::Curve(Preset::Silent.curve()));
        assert!(controller.step(&mut driver, Temperatures::default).is_err());
        assert!(smc.writes().is_empty());
    }

    #[test]
    fn gives_up_when_the_temperature_stays_missing() {
        let (_, mut driver, mut controller) = setup(Plan::Curve(Preset::Silent.curve()));
        controller.step(&mut driver, || at(60.0)).unwrap();
        for _ in 1..MAX_MISSING {
            assert_eq!(
                controller.step(&mut driver, Temperatures::default),
                Ok(None)
            );
        }
        assert!(controller.step(&mut driver, Temperatures::default).is_err());
    }

    #[test]
    fn stops_when_someone_else_takes_the_fans() {
        let (smc, mut driver, mut controller) = setup(Plan::Fixed(3000.0));
        controller
            .step(&mut driver, Temperatures::default)
            .unwrap()
            .unwrap();
        assert_eq!(
            controller.step(&mut driver, Temperatures::default),
            Ok(None)
        );
        smc.set("F1md", &[3]);
        assert!(controller.step(&mut driver, Temperatures::default).is_err());
    }

    #[test]
    fn a_panic_hands_back_a_shared_driver() {
        let (smc, driver, _) = setup(Plan::Fixed(3000.0));
        let driver = Arc::new(Mutex::new(driver));
        let guard = HandBackOnDrop(driver.clone());
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            let _guard = guard;
            let mut driver = lock(&driver);
            driver.set_rpm(3000.0).unwrap();
            panic!("expected by this test");
        }));
        assert!(result.is_err());
        assert_eq!((smc.bytes("F0md"), smc.rpm("F0Tg")), (vec![0], 0.0));
    }

    #[test]
    fn applies_the_plan_again_after_sleep() {
        let (smc, mut driver, mut controller) = setup(Plan::Fixed(3000.0));
        controller
            .step(&mut driver, Temperatures::default)
            .unwrap()
            .unwrap();
        hand_back(&mut driver).unwrap();
        assert_eq!(smc.bytes("F0md"), [0]);
        controller
            .step(&mut driver, Temperatures::default)
            .unwrap()
            .unwrap();
        assert_eq!((smc.bytes("F0md"), smc.rpm("F0Tg")), (vec![1], 3000.0));
    }
}
