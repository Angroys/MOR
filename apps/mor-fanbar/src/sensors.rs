// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): Sources/FanBar/SMCClient.swift and
// Sources/FanBar/HIDTemperature.swift. The sensor names come from the MIT-licensed
// exelban/stats catalogue; see THIRD_PARTY_NOTICES.md.

//! Which sensors exist on which Mac, and what they read.

use std::sync::Arc;
use std::time::{Duration, Instant};

use crate::hid::{HidSensors, HidTemperature};
use crate::smc::{SmcRead, SmcValue};

/// A powered-down block can hide its sensors, so an empty search is repeated this often.
const EMPTY_RETRY: Duration = Duration::from_secs(30);

const CPU: &[&str] = &[
    "TC0D", "TC0E", "TC0F", "TC0H", "TC0P", "TCAD", "Tp09", "Tp0T", "Tp01", "Tp05", "Tp0D", "Tp0H",
    "Tp0L", "Tp0P", "Tp0X", "Tp0b", "Tp1h", "Tp1t", "Tp1p", "Tp1l", "Tp0f", "Tp0j", "Te05", "Te0L",
    "Te0P", "Te0S", "Tf04", "Tf09", "Tf0A", "Tf0B", "Tf0D", "Tf0E", "Tf44", "Tf49", "Tf4A", "Tf4B",
    "Tf4D", "Tf4E", "Te09", "Te0H", "Tp0V", "Tp0Y", "Tp0e", "Tp00", "Tp04", "Tp08", "Tp0C", "Tp0G",
    "Tp0K", "Tp0O", "Tp0R", "Tp0U", "Tp0a", "Tp0d", "Tp0g", "Tp0m", "Tp0p", "Tp0u", "Tp0y",
];

/// M4 family only. A readable key alone does not say what it measures, so generations
/// are never mixed.
const CPU_M4: &[&str] = &[
    "Te05", "Te0S", "Te09", "Te0H", "Tp01", "Tp05", "Tp09", "Tp0D", "Tp0V", "Tp0Y", "Tp0b", "Tp0e",
];

const GPU: &[&str] = &[
    "TCGC", "TG0D", "TGDD", "TG0H", "TG0P", "Tg05", "Tg0D", "Tg0L", "Tg0T", "Tg0f", "Tg0j", "Tf14",
    "Tf18", "Tf19", "Tf1A", "Tf24", "Tf28", "Tf29", "Tf2A", "Tg0G", "Tg0H", "Tg1U", "Tg1k", "Tg0K",
    "Tg0d", "Tg0e", "Tg0k", "Tg0U", "Tg0X", "Tg0g", "Tg1Y", "Tg1c", "Tg1g",
];

const HID_CPU_CORES: &[&str] = &["pACC MTR Temp Sensor", "eACC MTR Temp Sensor"];
/// On the SoC itself; stands in for the CPU only when there are no core sensors.
const HID_CPU_DIE: &[&str] = &["PMU tdie"];
const HID_GPU: &[&str] = &["GPU MTR Temp Sensor"];
const HID_SSD: &[&str] = &["NAND CH"];

fn intel_core_keys() -> impl Iterator<Item = String> {
    (0..10).map(|core| format!("TC{core}C"))
}

fn cpu_keys(processor: &str) -> Vec<String> {
    let common = CPU.iter().map(|k| (*k).to_owned());
    match processor {
        "Apple M4" | "Apple M4 Pro" | "Apple M4 Max" => {
            CPU_M4.iter().map(|k| (*k).to_owned()).collect()
        }
        name if name.starts_with("Intel") => intel_core_keys().chain(common).collect(),
        _ => common.collect(),
    }
}

/// Intel per-core sensors measure the dies; package sensors would only dilute them.
fn prefer_cores(readable: Vec<String>) -> Vec<String> {
    let cores: Vec<_> = readable
        .iter()
        .filter(|k| intel_core_keys().any(|c| c == **k))
        .cloned()
        .collect();
    if cores.is_empty() { readable } else { cores }
}

fn processor_name() -> String {
    let mut buffer = [0_u8; 128];
    let mut size = buffer.len();
    // SAFETY: the name is a C string and `size` is the length of the buffer passed.
    let result = unsafe {
        libc::sysctlbyname(
            c"machdep.cpu.brand_string".as_ptr(),
            buffer.as_mut_ptr().cast(),
            &mut size,
            std::ptr::null_mut(),
            0,
        )
    };
    if result != 0 {
        return String::new();
    }
    String::from_utf8_lossy(&buffer[..size.min(buffer.len())])
        .trim_end_matches('\0')
        .to_owned()
}

fn decode(value: &SmcValue) -> Option<f64> {
    match (&value.data_type, value.bytes()) {
        (b"flt ", &[a, b, c, d]) => Some(f32::from_le_bytes([a, b, c, d]).into()),
        (b"sp78", &[a, b]) => Some(f64::from(i16::from_be_bytes([a, b])) / 256.0),
        _ => None,
    }
}

fn plausible(celsius: f64) -> bool {
    (10.0..=120.0).contains(&celsius)
}

fn average(values: &[f64]) -> Option<f64> {
    (!values.is_empty()).then(|| values.iter().sum::<f64>() / values.len() as f64)
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Temperatures {
    /// Average of the CPU sensors; the steadier value that fan curves follow.
    pub cpu: Option<f64>,
    pub cpu_hottest: Option<f64>,
    pub gpu: Option<f64>,
    pub ssd: Option<f64>,
    pub battery: Option<f64>,
}

impl Temperatures {
    /// The original's default curve input: the higher of CPU and GPU.
    pub fn chip(&self) -> Option<f64> {
        [self.cpu, self.gpu].into_iter().flatten().reduce(f64::max)
    }
}

/// One kind of sensor. Finds the keys that exist once, then reads only those.
struct Group {
    candidates: Vec<String>,
    found: Vec<String>,
    searched: Option<Instant>,
}

impl Group {
    fn new(candidates: Vec<String>) -> Self {
        Self {
            candidates,
            found: Vec::new(),
            searched: None,
        }
    }

    fn read(&mut self, smc: &dyn SmcRead) -> Vec<f64> {
        let search =
            self.found.is_empty() && self.searched.is_none_or(|t| t.elapsed() >= EMPTY_RETRY);
        if search {
            // Keep keys that are out of range now: an idle GPU can read near 0.
            let exists = |key: &&String| smc.read(key).is_ok_and(|v| decode(&v).is_some());
            self.found = prefer_cores(self.candidates.iter().filter(exists).cloned().collect());
            self.searched = Some(Instant::now());
        }
        self.found
            .iter()
            .filter_map(|key| decode(&smc.read(key).ok()?))
            .filter(|celsius| plausible(*celsius))
            .collect()
    }
}

pub struct SensorReader {
    smc: Arc<dyn SmcRead>,
    hid: Option<HidSensors>,
    cpu: Group,
    gpu: Group,
    ssd: Group,
    battery: Group,
}

impl SensorReader {
    /// `use_hid` allows the fallback to the HID sensors of the Mac this runs on.
    pub fn new(smc: Arc<dyn SmcRead>, use_hid: bool) -> Self {
        let owned = |keys: &[&str]| keys.iter().map(|k| (*k).to_owned()).collect();
        let ssd = (0..10).flat_map(|i| ["A", "B", "C", "P", "V"].map(|s| format!("TH{i}{s}")));
        Self {
            smc,
            hid: use_hid.then(HidSensors::default),
            cpu: Group::new(cpu_keys(&processor_name())),
            gpu: Group::new(owned(GPU)),
            ssd: Group::new(ssd.collect()),
            battery: Group::new((0..8).map(|i| format!("TB{i}T")).collect()),
        }
    }

    fn hid(&mut self, prefixes: &[&str]) -> Vec<f64> {
        let sensors = self
            .hid
            .as_mut()
            .map(|hid| hid.read(prefixes))
            .unwrap_or_default();
        sensors
            .into_iter()
            .map(|s| s.celsius)
            .filter(|c| plausible(*c))
            .collect()
    }

    fn cpu(&mut self) -> Vec<f64> {
        let mut values = self.cpu.read(&*self.smc);
        for prefixes in [HID_CPU_CORES, HID_CPU_DIE] {
            if values.is_empty() {
                values = self.hid(prefixes);
            }
        }
        values
    }

    /// Only what the menu bar title shows, which is far cheaper than [`Self::read`].
    pub fn cpu_hottest(&mut self) -> Option<f64> {
        self.cpu().into_iter().reduce(f64::max)
    }

    pub fn read_chip(&mut self) -> Temperatures {
        let cpu = self.cpu();
        let mut gpu = self.gpu.read(&*self.smc);
        if gpu.is_empty() {
            gpu = self.hid(HID_GPU);
        }
        Temperatures {
            cpu: average(&cpu),
            cpu_hottest: cpu.iter().copied().reduce(f64::max),
            gpu: average(&gpu),
            ..Temperatures::default()
        }
    }

    pub fn read(&mut self) -> Temperatures {
        let mut ssd = self.ssd.read(&*self.smc);
        if ssd.is_empty() {
            ssd = self.hid(HID_SSD);
        }
        Temperatures {
            ssd: average(&ssd),
            battery: average(&self.battery.read(&*self.smc)),
            ..self.read_chip()
        }
    }

    /// Every sensor behind [`Self::read`] with its raw value, for `sensors`.
    pub fn details(&mut self) -> Vec<(String, f64)> {
        self.read();
        let keys = [&self.cpu, &self.gpu, &self.ssd, &self.battery]
            .into_iter()
            .flat_map(|g| &g.found);
        let mut all: Vec<_> = keys
            .filter_map(|key| Some((key.clone(), decode(&self.smc.read(key).ok()?)?)))
            .collect();
        let hid = self
            .hid
            .as_mut()
            .map(|hid| hid.read(&[]))
            .unwrap_or_default();
        all.extend(
            hid.into_iter()
                .map(|HidTemperature { name, celsius }| (name, celsius)),
        );
        all
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::SimSmc;

    #[test]
    fn decodes_both_temperature_formats() {
        assert_eq!(
            decode(&SmcValue::new(*b"flt ", &41.5_f32.to_le_bytes())),
            Some(41.5)
        );
        assert_eq!(decode(&SmcValue::new(*b"sp78", &[0x2D, 0x80])), Some(45.5));
        assert_eq!(decode(&SmcValue::new(*b"ui8 ", &[40])), None);
    }

    #[test]
    fn averages_plausible_sensors_and_reports_the_hottest() {
        let smc = Arc::new(SimSmc::apple_silicon());
        smc.set("Tp05", &70_f32.to_le_bytes());
        smc.set("Tp09", &0_f32.to_le_bytes());
        smc.set("Tg0D", &80_f32.to_le_bytes());
        let mut reader = SensorReader::new(smc, false);
        let reading = reader.read();
        assert_eq!((reading.cpu, reading.cpu_hottest), (Some(66.0), Some(70.0)));
        assert_eq!(reading.chip(), Some(80.0));
        assert_eq!(reading.battery, None);
    }

    #[test]
    fn no_sensors_means_no_temperature() {
        let mut reader = SensorReader::new(Arc::new(SimSmc::empty()), false);
        assert_eq!(reader.read(), Temperatures::default());
        assert_eq!(reader.read().chip(), None);
    }

    #[test]
    fn generations_and_intel_cores_are_kept_apart() {
        assert!(!cpu_keys("Apple M4").contains(&"Tp0T".to_owned()));
        assert!(cpu_keys("Apple M2").contains(&"Tp0T".to_owned()));
        let readable = ["TC0P", "TC1C"].map(String::from).to_vec();
        assert_eq!(prefer_cores(readable), ["TC1C"]);
    }
}
