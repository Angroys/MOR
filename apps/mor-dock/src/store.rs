// SPDX-License-Identifier: GPL-3.0-or-later

//! Preset and backup files, and the steps that switch the Dock safely.

use std::fs::{self, DirBuilder, OpenOptions};
use std::io::{ErrorKind, Write};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use plist::Value;

use crate::prefs::Domain;
use crate::preset::{Layout, Problem};

const EXTENSION: &str = "plist";

pub struct Store {
    root: PathBuf,
}

#[derive(Debug, PartialEq)]
pub enum Applied {
    /// The Dock already looked like this; nothing was written.
    Unchanged,
    /// Written, with the previous layout saved under this backup name.
    Changed { backup: String },
}

pub fn check_name(name: &str) -> Result<(), String> {
    let allowed = |c: char| c.is_alphanumeric() || " -_.()&+".contains(c);
    let valid = (1..=60).contains(&name.chars().count())
        && name.chars().all(allowed)
        && !name.starts_with('.')
        && name.trim() == name;
    valid.then_some(()).ok_or_else(|| {
        "a name has 1 to 60 letters, digits, spaces or -_.()&+ and does not start with a dot".into()
    })
}

fn describe(path: &Path, error: impl std::fmt::Display) -> String {
    let name = path.file_name().unwrap_or_default().to_string_lossy();
    format!("{name}: {error}")
}

fn read(path: &Path) -> Result<Layout, String> {
    let value = Value::from_file(path).map_err(|e| describe(path, e))?;
    Layout::from_file(value).map_err(|e| describe(path, e))
}

/// Writes a complete file or none, readable only by the user, and checks it.
fn write(path: &Path, layout: &Layout, replace: bool) -> Result<(), String> {
    let fail = |e: std::io::Error| describe(path, e);
    if let Some(folder) = path.parent() {
        DirBuilder::new()
            .recursive(true)
            .mode(0o700)
            .create(folder)
            .map_err(fail)?;
    }
    let mut bytes = Vec::new();
    layout
        .to_file()
        .to_writer_binary(&mut bytes)
        .map_err(|e| describe(path, e))?;
    let temporary = path.with_extension(format!("tmp-{}", std::process::id()));
    let result = (|| {
        let mut file = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .mode(0o600)
            .open(&temporary)?;
        file.write_all(&bytes)?;
        file.sync_all()?;
        if replace {
            fs::rename(&temporary, path)
        } else {
            // Unlike a rename, a hard link never replaces an existing file.
            fs::hard_link(&temporary, path)
        }
    })();
    let _ = fs::remove_file(&temporary);
    result.map_err(|e| match e.kind() {
        ErrorKind::AlreadyExists => describe(path, "already exists"),
        _ => fail(e),
    })?;
    if read(path)? == *layout {
        Ok(())
    } else {
        Err(describe(path, "was not saved correctly"))
    }
}

impl Store {
    pub fn new(root: PathBuf) -> Self {
        Self { root }
    }

    fn path(&self, folder: &str, name: &str) -> Result<PathBuf, String> {
        check_name(name)?;
        Ok(self.root.join(folder).join(format!("{name}.{EXTENSION}")))
    }

    fn names(&self, folder: &str) -> Result<Vec<String>, String> {
        let folder = self.root.join(folder);
        let entries = match fs::read_dir(&folder) {
            Err(e) if e.kind() == ErrorKind::NotFound => return Ok(Vec::new()),
            result => result.map_err(|e| describe(&folder, e))?,
        };
        let mut names: Vec<_> = entries
            .filter_map(|entry| {
                let path = entry.ok()?.path();
                (path.extension()? == EXTENSION).then_some(())?;
                Some(path.file_stem()?.to_str()?.to_owned())
            })
            .filter(|name| check_name(name).is_ok())
            .collect();
        names.sort_by_key(|name| name.to_lowercase());
        Ok(names)
    }

    pub fn presets(&self) -> Result<Vec<String>, String> {
        self.names("presets")
    }

    /// Oldest first.
    pub fn backups(&self) -> Result<Vec<String>, String> {
        self.names("backups")
    }

    pub fn preset(&self, name: &str) -> Result<Layout, String> {
        read(&self.path("presets", name)?)
    }

    pub fn save(&self, name: &str, layout: &Layout, replace: bool) -> Result<(), String> {
        // Missing apps are fine here: they may be on a disk that is not connected.
        layout.check(|_| true).map_err(|e| e.to_string())?;
        write(&self.path("presets", name)?, layout, replace)
    }

    pub fn delete(&self, name: &str) -> Result<(), String> {
        let path = self.path("presets", name)?;
        fs::remove_file(&path).map_err(|e| describe(&path, e))
    }

    /// Validates, backs up, writes and verifies, in that order.
    pub fn switch(
        &self,
        domain: &Domain,
        name: &str,
        allow_missing: bool,
    ) -> Result<Applied, String> {
        let layout = self.preset(name)?;
        match layout.check(|path| path.exists()) {
            Err(Problem::Missing(_)) if allow_missing => {}
            result => result.map_err(|e| format!("{name} was not applied: {e}"))?,
        }
        self.apply(domain, &layout)
    }

    /// Puts a backup back. It was a working Dock, so missing apps are no obstacle.
    pub fn restore(&self, domain: &Domain, backup: &str) -> Result<Applied, String> {
        self.apply(domain, &read(&self.path("backups", backup)?)?)
    }

    fn apply(&self, domain: &Domain, layout: &Layout) -> Result<Applied, String> {
        let previous = domain.read()?;
        if previous.looks_like(layout) {
            return Ok(Applied::Unchanged);
        }
        let backup = self.back_up(&previous)?;
        if let Err(error) = domain.write(layout) {
            return Err(match domain.write(&previous) {
                Ok(()) => format!("{error}. The previous Dock was put back"),
                Err(undo) => format!("{error}. Undoing failed too ({undo}); see backup {backup}"),
            });
        }
        Ok(Applied::Changed { backup })
    }

    fn back_up(&self, layout: &Layout) -> Result<String, String> {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(|e| e.to_string())?;
        let name = format!("dock-{:013}", now.as_millis());
        write(&self.path("backups", &name)?, layout, false)
            .map_err(|e| format!("nothing was changed, because the backup failed: {e}"))?;
        Ok(name)
    }
}

#[cfg(test)]
mod tests {
    use std::sync::atomic::{AtomicU32, Ordering};

    use super::*;
    use crate::preset::tests::{layout, tile};

    /// A throwaway folder that also holds the preferences: a domain can be a path, and
    /// then nothing is left in the user's Preferences folder. Never the Dock's domain.
    struct Sandbox {
        domain: Domain,
        store: Store,
    }

    impl Sandbox {
        fn new() -> Self {
            static COUNT: AtomicU32 = AtomicU32::new(0);
            let count = COUNT.fetch_add(1, Ordering::SeqCst);
            let name = format!("mor-dock-test-{}-{count}", std::process::id());
            let root = std::env::temp_dir().join(name);
            fs::create_dir_all(&root).unwrap();
            let domain = Domain::new(root.join("domain").to_str().unwrap());
            assert!(!domain.is_dock());
            Self {
                store: Store::new(root),
                domain,
            }
        }
    }

    impl Drop for Sandbox {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.store.root);
        }
    }

    /// Items that exist on every Mac.
    fn real(names: &[&str]) -> Layout {
        let apps = names.iter().map(|n| {
            tile(
                "file-tile",
                n,
                &format!("file:///System/Applications/{n}.app/"),
            )
        });
        Layout {
            apps: Some(apps.collect()),
            ..layout(&[])
        }
    }

    #[test]
    fn names_cannot_escape_the_folder() {
        for good in ["Work", "Café 2", "a.b", "R&D (new)"] {
            assert_eq!(check_name(good), Ok(()), "{good}");
        }
        for bad in [
            "",
            "..",
            ".hidden",
            "a/b",
            "../x",
            "a:b",
            " a",
            "a ",
            "a\0",
            "a\n",
            &"x".repeat(61),
        ] {
            assert!(check_name(bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn saves_lists_and_deletes() {
        let s = Sandbox::new();
        assert_eq!(s.store.presets(), Ok(vec![]));
        s.store.save("work", &layout(&["One"]), false).unwrap();
        s.store.save("Home", &layout(&["Two"]), false).unwrap();
        assert_eq!(s.store.presets().unwrap(), ["Home", "work"]);
        assert!(s.store.save("work", &layout(&["Two"]), false).is_err());
        assert_eq!(s.store.preset("work").unwrap(), layout(&["One"]));
        s.store.save("work", &layout(&["Two"]), true).unwrap();
        assert_eq!(s.store.preset("work").unwrap(), layout(&["Two"]));
        s.store.delete("work").unwrap();
        assert_eq!(s.store.presets().unwrap(), ["Home"]);
        assert!(s.store.delete("work").is_err());
        assert!(s.store.save("empty", &Layout::default(), false).is_err());
    }

    #[test]
    fn preferences_round_trip_every_value_type() {
        let s = Sandbox::new();
        assert_eq!(s.domain.read(), Ok(Layout::default()));
        let mut full = layout(&["One", "Two"]);
        full.apps.as_mut().unwrap()[0]
            .as_dictionary_mut()
            .unwrap()
            .extend([
                (
                    "date".to_owned(),
                    Value::Date(SystemTime::UNIX_EPOCH.into()),
                ),
                ("flag".to_owned(), Value::Boolean(true)),
                ("real".to_owned(), Value::Real(1.5)),
                ("negative".to_owned(), Value::from(-7_i64)),
            ]);
        s.domain.write(&full).unwrap();
        assert_eq!(s.domain.read(), Ok(full));
        s.domain.write(&Layout::default()).unwrap();
        assert_eq!(s.domain.read(), Ok(Layout::default()));
    }

    #[test]
    fn switching_backs_up_first_and_can_be_undone() {
        let s = Sandbox::new();
        let (before, after) = (real(&["Calculator"]), real(&["Chess", "Calculator"]));
        s.domain.write(&before).unwrap();
        s.store.save("next", &after, false).unwrap();

        let Applied::Changed { backup } = s.store.switch(&s.domain, "next", false).unwrap() else {
            panic!("nothing changed")
        };
        assert_eq!(s.domain.read(), Ok(after));
        assert_eq!(
            s.store.switch(&s.domain, "next", false),
            Ok(Applied::Unchanged)
        );
        assert_eq!(s.store.backups().unwrap(), std::slice::from_ref(&backup));

        s.store.restore(&s.domain, &backup).unwrap();
        assert_eq!(s.domain.read(), Ok(before));
    }

    #[test]
    fn missing_apps_need_permission() {
        let s = Sandbox::new();
        s.domain.write(&real(&["Calculator"])).unwrap();
        s.store
            .save("gone", &layout(&["No Such App 123"]), false)
            .unwrap();
        assert!(
            s.store
                .switch(&s.domain, "gone", false)
                .unwrap_err()
                .contains("No Such App 123")
        );
        assert_eq!(s.domain.read(), Ok(real(&["Calculator"])));
        assert_eq!(s.store.backups(), Ok(vec![]));
        assert!(s.store.switch(&s.domain, "gone", true).is_ok());
    }

    #[test]
    fn a_damaged_preset_changes_nothing() {
        let s = Sandbox::new();
        s.domain.write(&real(&["Calculator"])).unwrap();
        s.store.save("bad", &real(&["Chess"]), false).unwrap();
        fs::write(s.store.path("presets", "bad").unwrap(), "garbage").unwrap();
        assert!(s.store.switch(&s.domain, "bad", true).is_err());
        assert_eq!(s.domain.read(), Ok(real(&["Calculator"])));
    }

    #[test]
    fn a_failed_backup_changes_nothing() {
        let s = Sandbox::new();
        s.domain.write(&real(&["Calculator"])).unwrap();
        s.store.save("next", &real(&["Chess"]), false).unwrap();
        // A file where the backup folder should be.
        fs::write(s.store.root.join("backups"), "").unwrap();
        assert!(
            s.store
                .switch(&s.domain, "next", false)
                .unwrap_err()
                .contains("backup failed")
        );
        assert_eq!(s.domain.read(), Ok(real(&["Calculator"])));
    }
}
