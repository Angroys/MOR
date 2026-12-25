//! Settings, stored in the app's preferences domain with the original's key names.

use std::collections::BTreeSet;
use std::ptr;

use objc2_core_foundation::{
    CFArray, CFBoolean, CFNumber, CFPreferencesAppSynchronize, CFPreferencesCopyAppValue,
    CFPreferencesGetAppBooleanValue, CFPreferencesSetAppValue, CFRetained, CFString, CFType,
};

use crate::gesture::GestureConfig;

pub const DOMAIN: &str = "dev.mor.middleclick";
const TRACKPAD_DOMAIN: &str = "com.apple.driver.AppleBluetoothMultitouch.trackpad";

pub const DEFAULT_FINGERS: usize = 3;
pub const FINGER_RANGE: std::ops::RangeInclusive<usize> = 2..=10;

#[derive(Clone, Debug)]
pub struct Settings {
    pub gesture: GestureConfig,
    /// Bundle identifiers of apps that keep their normal clicks.
    pub ignored: BTreeSet<String>,
}

impl Settings {
    pub fn load() -> Self {
        CFPreferencesAppSynchronize(&CFString::from_str(DOMAIN));
        Self {
            gesture: GestureConfig {
                fingers: valid_fingers(number("fingers")),
                allow_more: boolean("allowMoreFingers").unwrap_or(false),
                tap_to_click: boolean("tapToClick").unwrap_or_else(system_tap_to_click),
                max_distance: positive(number("maxDistanceDelta"), 0.05) as f32,
                max_time: positive(number("maxTimeDelta"), 300.0) / 1000.0,
            },
            ignored: strings("ignoredAppBundles"),
        }
    }
}

fn valid_fingers(value: Option<f64>) -> usize {
    value
        .map(|value| value as usize)
        .filter(|fingers| FINGER_RANGE.contains(fingers))
        .unwrap_or(DEFAULT_FINGERS)
}

fn positive(value: Option<f64>, default: f64) -> f64 {
    value
        .filter(|value| value.is_finite() && *value > 0.0)
        .unwrap_or(default)
}

pub fn save_fingers(fingers: Option<usize>) {
    let value = fingers.map(|fingers| CFNumber::new_i64(fingers as i64));
    save("fingers", value.as_deref().map(|value| value.as_ref()));
}

pub fn save_allow_more(allow: bool) {
    save("allowMoreFingers", Some(CFBoolean::new(allow).as_ref()));
}

/// `None` goes back to following the system's tap to click setting.
pub fn save_tap_to_click(tap: Option<bool>) {
    save("tapToClick", tap.map(|tap| CFBoolean::new(tap).as_ref()));
}

pub fn save_ignored(bundles: &BTreeSet<String>) {
    let strings: Vec<_> = bundles
        .iter()
        .map(|bundle| CFString::from_str(bundle))
        .collect();
    save(
        "ignoredAppBundles",
        Some(CFArray::from_retained_objects(&strings).as_ref()),
    );
}

pub fn system_tap_to_click() -> bool {
    trackpad_setting("Clicking")
}

pub fn system_three_finger_drag() -> bool {
    trackpad_setting("TrackpadThreeFingerDrag")
}

/// The system stores 0 or 2 here.
pub fn system_three_finger_tap() -> bool {
    trackpad_setting("TrackpadThreeFingerTapGesture")
}

fn trackpad_setting(key: &str) -> bool {
    // SAFETY: the last argument may be null.
    unsafe {
        CFPreferencesGetAppBooleanValue(
            &CFString::from_str(key),
            &CFString::from_str(TRACKPAD_DOMAIN),
            ptr::null_mut(),
        )
    }
}

fn value(key: &str) -> Option<CFRetained<CFType>> {
    CFPreferencesCopyAppValue(&CFString::from_str(key), &CFString::from_str(DOMAIN))
}

fn save(key: &str, value: Option<&CFType>) {
    if crate::events::dry_run() {
        return;
    }
    let domain = CFString::from_str(DOMAIN);
    // SAFETY: every caller passes a property list type.
    unsafe { CFPreferencesSetAppValue(&CFString::from_str(key), value, &domain) };
    CFPreferencesAppSynchronize(&domain);
}

fn boolean(key: &str) -> Option<bool> {
    let value = value(key)?;
    if let Some(value) = value.downcast_ref::<CFBoolean>() {
        return Some(value.as_bool());
    }
    Some(value.downcast_ref::<CFNumber>()?.as_i64()? != 0)
}

fn number(key: &str) -> Option<f64> {
    value(key)?.downcast_ref::<CFNumber>()?.as_f64()
}

fn strings(key: &str) -> BTreeSet<String> {
    let value = value(key);
    let Some(array) = value
        .as_ref()
        .and_then(|value| value.downcast_ref::<CFArray>())
    else {
        return BTreeSet::new();
    };
    // SAFETY: preference arrays only contain property list objects, which are all CFTypes.
    let array: &CFArray<CFType> = unsafe { array.cast_unchecked() };
    array
        .iter()
        .filter_map(|item| {
            item.downcast_ref::<CFString>()
                .map(|string| string.to_string())
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn invalid_values_use_the_defaults() {
        assert_eq!(valid_fingers(None), 3);
        assert_eq!(valid_fingers(Some(0.0)), 3);
        assert_eq!(valid_fingers(Some(-4.0)), 3);
        assert_eq!(valid_fingers(Some(1.0)), 3);
        assert_eq!(valid_fingers(Some(4.0)), 4);
        assert_eq!(valid_fingers(Some(11.0)), 3);
        assert_eq!(positive(Some(-1.0), 300.0), 300.0);
        assert_eq!(positive(Some(f64::NAN), 300.0), 300.0);
        assert_eq!(positive(Some(150.0), 300.0), 150.0);
    }
}
