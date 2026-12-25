// SPDX-License-Identifier: GPL-3.0-or-later

//! The Dock's lists in the preferences system. CFPreferences goes through cfprefsd, so
//! nothing here edits the plist file behind its back.

use std::io::Cursor;

use objc2_core_foundation::{
    CFArray, CFData, CFDictionary, CFPreferencesCopyValue, CFPreferencesSetMultiple,
    CFPreferencesSynchronize, CFPropertyList, CFPropertyListCreateData,
    CFPropertyListCreateWithData, CFPropertyListFormat, CFRetained, CFString, CFType,
    kCFPreferencesAnyHost, kCFPreferencesCurrentUser,
};
use plist::Value;

use crate::preset::{APPS, Layout, OTHERS};

pub const DOCK: &str = "com.apple.dock";

/// One preferences domain of the current user.
pub struct Domain {
    name: String,
}

fn user() -> &'static CFString {
    // SAFETY: a constant that CoreFoundation initialises at load time.
    unsafe { kCFPreferencesCurrentUser }
}

fn any_host() -> &'static CFString {
    // SAFETY: a constant that CoreFoundation initialises at load time.
    unsafe { kCFPreferencesAnyHost }
}

impl Domain {
    pub fn new(name: &str) -> Self {
        Self {
            name: name.to_owned(),
        }
    }

    pub fn is_dock(&self) -> bool {
        self.name.eq_ignore_ascii_case(DOCK)
    }

    fn id(&self) -> CFRetained<CFString> {
        CFString::from_str(&self.name)
    }

    fn synchronize(&self) -> Result<(), String> {
        if CFPreferencesSynchronize(&self.id(), user(), any_host()) {
            Ok(())
        } else {
            Err(format!(
                "cannot synchronise the preferences of {}",
                self.name
            ))
        }
    }

    pub fn read(&self) -> Result<Layout, String> {
        self.synchronize()?;
        Ok(Layout {
            apps: self.list(APPS)?,
            others: self.list(OTHERS)?,
        })
    }

    fn list(&self, key: &str) -> Result<Option<Vec<Value>>, String> {
        let value =
            CFPreferencesCopyValue(&CFString::from_str(key), &self.id(), user(), any_host());
        match value.map(|value| from_cf(&value)).transpose()? {
            None => Ok(None),
            Some(Value::Array(tiles)) => Ok(Some(tiles)),
            Some(_) => Err(format!("{key} in {} is not a list", self.name)),
        }
    }

    /// Replaces both lists together and checks that they arrived. Lists that the layout
    /// lacks are removed. Other preferences are left alone.
    pub fn write(&self, layout: &Layout) -> Result<(), String> {
        let mut keys = Vec::new();
        let mut values = Vec::new();
        let mut removed = Vec::new();
        for (name, tiles) in [(APPS, &layout.apps), (OTHERS, &layout.others)] {
            match tiles {
                Some(tiles) => {
                    keys.push(CFString::from_str(name));
                    values.push(to_cf(&Value::Array(tiles.clone()))?);
                }
                None => removed.push(CFString::from_str(name)),
            }
        }
        let keys: Vec<&CFString> = keys.iter().map(|k| &**k).collect();
        let values: Vec<&CFType> = values.iter().map(|v| &**v).collect();
        let set = CFDictionary::<CFString, CFType>::from_slices(&keys, &values);
        let removed = CFArray::from_retained_objects(&removed);
        // SAFETY: the keys are strings and the values are property lists, as required.
        unsafe {
            CFPreferencesSetMultiple(
                Some(set.as_opaque()),
                Some(removed.as_opaque()),
                &self.id(),
                user(),
                any_host(),
            );
        }
        if self.read()? == *layout {
            Ok(())
        } else {
            Err(format!(
                "the preferences of {} did not accept the layout",
                self.name
            ))
        }
    }
}

// The binary property list format carries values between the two libraries, which keeps
// every type (including bookmarks and dates) without converting each one by hand.

fn from_cf(value: &CFPropertyList) -> Result<Value, String> {
    // SAFETY: the value came from CFPreferences, so it is a property list, and a null error
    // pointer is allowed.
    let data = unsafe {
        CFPropertyListCreateData(
            None,
            Some(value),
            CFPropertyListFormat::BinaryFormat_v1_0,
            0,
            std::ptr::null_mut(),
        )
    }
    .ok_or("cannot read a preference value")?;
    Value::from_reader(Cursor::new(data.to_vec())).map_err(|e| e.to_string())
}

fn to_cf(value: &Value) -> Result<CFRetained<CFPropertyList>, String> {
    let mut bytes = Vec::new();
    value
        .to_writer_binary(&mut bytes)
        .map_err(|e| e.to_string())?;
    // SAFETY: null format and error pointers are allowed; 0 asks for an immutable value.
    unsafe {
        CFPropertyListCreateWithData(
            None,
            Some(&CFData::from_bytes(&bytes)),
            0,
            std::ptr::null_mut(),
            std::ptr::null_mut(),
        )
    }
    .ok_or_else(|| "cannot convert the layout to a preference value".into())
}
