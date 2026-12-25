// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): the HID part of
// Sources/AppleSMC/AppleSMC.c.

//! Apple silicon's HID temperature sensors, used where the SMC has no readable key.

use std::ffi::c_void;
use std::ptr::NonNull;

use objc2_core_foundation::{CFArray, CFDictionary, CFNumber, CFRetained, CFString, CFType};

const TEMPERATURE_EVENT: i64 = 15;
const TEMPERATURE_FIELD: i32 = 15 << 16;

// Exported by IOKit but missing from the SDK's headers.
#[link(name = "IOKit", kind = "framework")]
unsafe extern "C" {
    fn IOHIDEventSystemClientCreate(allocator: *const c_void) -> *mut CFType;
    fn IOHIDEventSystemClientSetMatching(client: &CFType, matching: &CFDictionary) -> i32;
    fn IOHIDEventSystemClientCopyServices(client: &CFType) -> *mut CFArray;
    fn IOHIDServiceClientCopyProperty(service: &CFType, key: &CFString) -> *mut CFType;
    fn IOHIDServiceClientCopyEvent(
        service: &CFType,
        kind: i64,
        options: i32,
        timeout: i64,
    ) -> *mut CFType;
    fn IOHIDEventGetFloatValue(event: &CFType, field: i32) -> f64;
}

/// Takes ownership of the result of a Create or Copy function.
///
/// # Safety
/// `pointer` must be null or an owned reference to a CF object of type `T`.
unsafe fn owned<T: ?Sized + objc2_core_foundation::Type>(pointer: *mut T) -> Option<CFRetained<T>> {
    // SAFETY: promised by the caller.
    NonNull::new(pointer).map(|p| unsafe { CFRetained::from_raw(p) })
}

pub struct HidTemperature {
    pub name: String,
    pub celsius: f64,
}

struct Sensor {
    name: String,
    service: CFRetained<CFType>,
}

struct Client {
    /// Must outlive its services.
    _client: CFRetained<CFType>,
    sensors: Vec<Sensor>,
}

/// Finding the sensors costs far more than reading them, so they are found once.
#[derive(Default)]
pub struct HidSensors(Option<Client>);

impl HidSensors {
    /// Sensors whose name starts with one of the prefixes, or all without prefixes.
    pub fn read(&mut self, prefixes: &[&str]) -> Vec<HidTemperature> {
        if self.0.is_none() {
            self.0 = discover();
        }
        let Some(client) = &self.0 else {
            return Vec::new();
        };
        let mut matched = false;
        let mut readings = Vec::new();
        for sensor in &client.sensors {
            if !prefixes.is_empty() && !prefixes.iter().any(|p| sensor.name.starts_with(p)) {
                continue;
            }
            matched = true;
            // SAFETY: the service is alive; CopyEvent returns null or an owned event.
            let celsius = unsafe {
                owned(IOHIDServiceClientCopyEvent(
                    &sensor.service,
                    TEMPERATURE_EVENT,
                    0,
                    0,
                ))
                .map(|event| IOHIDEventGetFloatValue(&event, TEMPERATURE_FIELD))
            };
            if let Some(celsius) = celsius.filter(|c| c.is_finite()) {
                readings.push(HidTemperature {
                    name: sensor.name.clone(),
                    celsius,
                });
            }
        }
        if matched && readings.is_empty() {
            // The services went stale, for example after sleep: search again next time.
            self.0 = None;
        }
        readings
    }
}

fn discover() -> Option<Client> {
    // Apple's vendor usage page, temperature sensor usage.
    let matching = CFDictionary::from_slices(
        &[
            &*CFString::from_static_str("PrimaryUsagePage"),
            &*CFString::from_static_str("PrimaryUsage"),
        ],
        &[&*CFNumber::new_i32(0xff00), &*CFNumber::new_i32(0x0005)],
    );
    let product = CFString::from_static_str("Product");
    // SAFETY: Create and Copy functions return null or an owned object of the declared
    // type, and all arguments are live objects of the types these functions expect.
    unsafe {
        let client = owned(IOHIDEventSystemClientCreate(std::ptr::null()))?;
        IOHIDEventSystemClientSetMatching(&client, matching.as_opaque());
        let services = owned(IOHIDEventSystemClientCopyServices(&client))?;
        let services = CFRetained::cast_unchecked::<CFArray<CFType>>(services);
        let sensors: Vec<Sensor> = services
            .iter()
            .filter_map(|service| {
                let name = owned(IOHIDServiceClientCopyProperty(&service, &product))?;
                Some(Sensor {
                    name: name.downcast_ref::<CFString>()?.to_string(),
                    service,
                })
            })
            .collect();
        (!sensors.is_empty()).then_some(Client {
            _client: client,
            sensors,
        })
    }
}
