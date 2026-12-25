//! Settings and the remembered apps, stored in the app's preferences domain. The keys and
//! formats are the original's, so its preferences can be imported.

use std::collections::BTreeMap;

use objc2_core_foundation::{
    CFBoolean, CFDictionary, CFNumber, CFPreferencesAppSynchronize, CFPreferencesCopyAppValue,
    CFPreferencesSetAppValue, CFRetained, CFString, CFType,
};

use crate::policy::WindowState;

pub const DOMAIN: &str = "dev.mor.fullscreenkeeper";

/// Bundle identifiers with the name to show for each.
pub type Apps = BTreeMap<String, String>;

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Settings {
    pub reopen: bool,
    pub force_fn_f: bool,
    /// Apps that were quit in full screen, or are in full screen now.
    pub remembered: Apps,
    /// Apps that were seen replacing their first window with another one.
    pub settling: Apps,
    pub ignored: Apps,
}

impl Settings {
    pub fn load() -> Self {
        CFPreferencesAppSynchronize(&CFString::from_str(DOMAIN));
        let ignored = apps_from(value("IgnoredApplications").as_deref(), |_| true);
        let mut remembered = apps_from(value("Applications").as_deref(), |entry| {
            entry.is_some_and(|entry| {
                field(entry, "fullscreen").is_some_and(|value| truth(&value) == Some(true))
            })
        });
        remembered.retain(|bundle, _| !ignored.contains_key(bundle));
        Self {
            reopen: value("ReopenInFullScreen")
                .and_then(|value| truth(&value))
                .unwrap_or(true),
            force_fn_f: value("ForceFnF")
                .and_then(|value| truth(&value))
                .unwrap_or(false),
            remembered,
            settling: apps_from(value("SettleApplications").as_deref(), |entry| {
                entry.is_some()
            }),
            ignored,
        }
    }

    pub fn save(&self) {
        save("ReopenInFullScreen", CFBoolean::new(self.reopen));
        save("ForceFnF", CFBoolean::new(self.force_fn_f));
        save("Applications", &dictionary(&self.remembered, true));
        save("SettleApplications", &dictionary(&self.settling, false));
        save("IgnoredApplications", &dictionary(&self.ignored, false));
        CFPreferencesAppSynchronize(&CFString::from_str(DOMAIN));
    }

    pub fn state(&self, bundle: &str) -> WindowState {
        if self.remembered.contains_key(bundle) && !self.ignored.contains_key(bundle) {
            WindowState::Fullscreen
        } else {
            WindowState::Windowed
        }
    }

    pub fn settles(&self, bundle: &str) -> bool {
        // These apps are known to show a temporary start window.
        const BUILT_IN: [&str; 1] = ["com.openai.codex"];
        BUILT_IN.contains(&bundle) || self.settling.contains_key(bundle)
    }

    pub fn ignore(&mut self, bundle: &str, name: &str) {
        self.remembered.remove(bundle);
        self.settling.remove(bundle);
        self.ignored.insert(bundle.into(), name.into());
    }
}

fn value(key: &str) -> Option<CFRetained<CFType>> {
    CFPreferencesCopyAppValue(&CFString::from_str(key), &CFString::from_str(DOMAIN))
}

fn save(key: &str, value: &CFType) {
    let (key, domain) = (CFString::from_str(key), CFString::from_str(DOMAIN));
    // SAFETY: every caller passes a property list type.
    unsafe { CFPreferencesSetAppValue(&key, Some(value), &domain) };
}

fn truth(value: &CFType) -> Option<bool> {
    match value.downcast_ref::<CFBoolean>() {
        Some(value) => Some(value.as_bool()),
        None => value
            .downcast_ref::<CFNumber>()?
            .as_i64()
            .map(|value| value != 0),
    }
}

/// Views a property list dictionary, whose keys are always strings.
fn typed(value: &CFType) -> Option<&CFDictionary<CFString, CFType>> {
    let dictionary = value.downcast_ref::<CFDictionary>()?;
    // SAFETY: property list dictionaries have string keys and CFType values.
    Some(unsafe { dictionary.cast_unchecked() })
}

fn field(dictionary: &CFDictionary<CFString, CFType>, key: &str) -> Option<CFRetained<CFType>> {
    dictionary.get(&CFString::from_str(key))
}

/// Reads `{ bundle identifier: { name: ... } }`, keeping the entries that `keep` accepts.
fn apps_from(
    value: Option<&CFType>,
    keep: impl Fn(Option<&CFDictionary<CFString, CFType>>) -> bool,
) -> Apps {
    let Some(dictionary) = value.and_then(typed) else {
        return Apps::new();
    };
    let (bundles, entries) = dictionary.to_vecs();
    bundles
        .iter()
        .zip(&entries)
        .filter_map(|(bundle, entry)| {
            let entry = typed(entry);
            if !keep(entry) {
                return None;
            }
            let name = entry
                .and_then(|entry| field(entry, "name"))
                .and_then(|name| name.downcast_ref::<CFString>().map(|name| name.to_string()));
            let bundle = bundle.to_string();
            Some((bundle.clone(), name.unwrap_or(bundle)))
        })
        .collect()
}

type Entry = CFDictionary<CFString, CFType>;

fn dictionary(apps: &Apps, fullscreen: bool) -> CFRetained<CFDictionary<CFString, Entry>> {
    let (name_key, fullscreen_key) = (CFString::from_str("name"), CFString::from_str("fullscreen"));
    let bundles: Vec<_> = apps
        .keys()
        .map(|bundle| CFString::from_str(bundle))
        .collect();
    let entries: Vec<CFRetained<Entry>> = apps
        .values()
        .map(|name| {
            let name = CFString::from_str(name);
            let keys = [&*name_key, &*fullscreen_key];
            let values = [name.as_ref(), CFBoolean::new(true).as_ref()];
            let count = if fullscreen { 2 } else { 1 };
            CFDictionary::from_slices(&keys[..count], &values[..count])
        })
        .collect();
    let bundles: Vec<&CFString> = bundles.iter().map(|bundle| &**bundle).collect();
    let entries: Vec<&Entry> = entries.iter().map(|entry| &**entry).collect();
    CFDictionary::from_slices(&bundles, &entries)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn apps(entries: &[(&str, &str)]) -> Apps {
        entries
            .iter()
            .map(|(bundle, name)| ((*bundle).into(), (*name).into()))
            .collect()
    }

    #[test]
    fn apps_survive_a_round_trip() {
        let expected = apps(&[("com.example.a", "A"), ("com.example.b", "B")]);
        let fullscreen = |entry: Option<&CFDictionary<CFString, CFType>>| {
            entry.is_some_and(|entry| field(entry, "fullscreen").is_some())
        };
        let saved = dictionary(&expected, true);
        assert_eq!(apps_from(Some(saved.as_ref()), fullscreen), expected);
        let saved = dictionary(&expected, false);
        assert_eq!(apps_from(Some(saved.as_ref()), |_| true), expected);
        assert_eq!(apps_from(Some(saved.as_ref()), fullscreen), Apps::new());
    }

    #[test]
    fn damaged_preferences_are_empty() {
        assert_eq!(apps_from(None, |_| true), Apps::new());
        assert_eq!(
            apps_from(Some(CFString::from_str("text").as_ref()), |_| true),
            Apps::new()
        );
        assert_eq!(
            apps_from(Some(CFBoolean::new(true).as_ref()), |_| true),
            Apps::new()
        );
    }

    #[test]
    fn ignored_apps_are_forgotten() {
        let mut settings = Settings {
            remembered: apps(&[("com.example.a", "A")]),
            ..Default::default()
        };
        assert_eq!(settings.state("com.example.a"), WindowState::Fullscreen);
        assert_eq!(settings.state("com.example.b"), WindowState::Windowed);
        settings.ignore("com.example.a", "A");
        assert_eq!(settings.state("com.example.a"), WindowState::Windowed);
        assert!(settings.remembered.is_empty());
    }
}
