// SPDX-License-Identifier: GPL-3.0-or-later

//! Saves, lists, switches and deletes Dock presets.

#[cfg(not(target_os = "macos"))]
compile_error!("mor-dock needs macOS");

mod menubar;
mod prefs;
mod preset;
mod store;

use std::fmt::Write as _;
use std::io::Write as _;
use std::path::PathBuf;
use std::process::{Command, ExitCode};

use prefs::{DOCK, Domain};
use store::{Applied, Store};

const USAGE: &str = "\
mor-dock: presets for the Dock

  mor-dock                    show the menu bar item
  mor-dock current            print what is in the Dock now
  mor-dock list               print the presets; * marks the current one
  mor-dock save NAME          save the Dock as a preset (--force replaces one)
  mor-dock show NAME          print and check a preset
  mor-dock switch NAME        apply a preset and restart the Dock
  mor-dock delete NAME        delete a preset
  mor-dock backups            print the automatic backups, oldest first
  mor-dock restore [BACKUP]   put back a backup, by default the newest

Options
  --allow-missing    switch even if some apps are not on this Mac
  --no-restart       change the preferences but do not restart the Dock
  --domain NAME      use another preferences domain, for testing (never restarts the Dock)
  --data-dir FOLDER  keep presets and backups in another folder
";

/// The Dock's preferences, the preset files, and whether to restart the Dock.
pub struct App {
    pub domain: Domain,
    pub store: Store,
    restart: bool,
}

impl App {
    pub fn save(&self, name: &str, replace: bool) -> Result<(), String> {
        self.store.save(name, &self.domain.read()?, replace)
    }

    pub fn switch(&self, name: &str, allow_missing: bool) -> Result<String, String> {
        self.finish(self.store.switch(&self.domain, name, allow_missing)?)
    }

    pub fn restore(&self, backup: Option<&str>) -> Result<String, String> {
        let newest = match backup {
            Some(name) => name.to_owned(),
            None => self
                .store
                .backups()?
                .pop()
                .ok_or("there is no backup yet")?,
        };
        self.finish(self.store.restore(&self.domain, &newest)?)
    }

    fn finish(&self, applied: Applied) -> Result<String, String> {
        let Applied::Changed { backup } = applied else {
            return Ok("the Dock already looks like this\n".into());
        };
        let mut message = format!("applied; the previous layout is backup {backup}\n");
        if self.restart && self.domain.is_dock() {
            // The Dock reads its lists only at launch. launchd starts it again at once.
            let status = Command::new("/usr/bin/killall").arg("Dock").status();
            if !status.is_ok_and(|s| s.success()) {
                return Err(format!(
                    "{message}but the Dock did not restart; run `killall Dock`"
                ));
            }
        } else {
            message += "the Dock was not restarted\n";
        }
        Ok(message)
    }

    /// Every preset, and whether it is what the Dock shows now.
    pub fn presets(&self) -> Result<Vec<(String, bool)>, String> {
        let current = self.domain.read()?;
        let matches = |name: &str| {
            self.store
                .preset(name)
                .is_ok_and(|p| p.looks_like(&current))
        };
        Ok(self
            .store
            .presets()?
            .into_iter()
            .map(|n| (n.clone(), matches(&n)))
            .collect())
    }
}

fn items(layout: &preset::Layout) -> String {
    let mut out = String::new();
    for (title, tiles) in [
        ("Apps", &layout.apps),
        ("Folders and files", &layout.others),
    ] {
        let _ = writeln!(out, "{title}:");
        for tile in tiles.iter().flatten() {
            let _ = writeln!(out, "  {}", preset::label(tile));
        }
    }
    out
}

fn run(args: impl Iterator<Item = String>) -> Result<String, String> {
    let mut words = Vec::new();
    let (mut force, mut allow_missing, mut restart) = (false, false, true);
    let mut domain = DOCK.to_owned();
    let mut folder = None;
    let mut args = args;
    while let Some(arg) = args.next() {
        let mut value = || {
            args.next()
                .filter(|v| !v.is_empty())
                .ok_or(format!("{arg} needs a value"))
        };
        match arg.as_str() {
            "-h" | "--help" | "help" => return Ok(USAGE.into()),
            "--force" => force = true,
            "--allow-missing" => allow_missing = true,
            "--no-restart" => restart = false,
            "--domain" => domain = value()?,
            "--data-dir" => folder = Some(PathBuf::from(value()?)),
            option if option.starts_with('-') => return Err(format!("unknown option {option}")),
            _ => words.push(arg),
        }
    }
    let folder = match folder {
        Some(folder) => folder,
        None => PathBuf::from(std::env::var_os("HOME").ok_or("HOME is not set")?)
            .join("Library/Application Support/mor-dock"),
    };
    let app = App {
        domain: Domain::new(&domain),
        store: Store::new(folder),
        restart,
    };

    let words: Vec<&str> = words.iter().map(String::as_str).collect();
    match words[..] {
        [] => menubar::run(app).map(|()| String::new()),
        ["current"] => Ok(items(&app.domain.read()?)),
        ["list"] => Ok(app
            .presets()?
            .iter()
            .fold(String::new(), |mut out, (name, current)| {
                let _ = writeln!(out, "{} {name}", if *current { '*' } else { ' ' });
                out
            })),
        ["save", name] => app.save(name, force).map(|()| format!("saved {name}\n")),
        ["show", name] => {
            let layout = app.store.preset(name)?;
            let verdict = match layout.check(|path| path.exists()) {
                Ok(()) => "ready to apply".to_owned(),
                Err(problem) => problem.to_string(),
            };
            Ok(format!("{}{verdict}\n", items(&layout)))
        }
        ["switch", name] => app.switch(name, allow_missing),
        ["delete", name] => app.store.delete(name).map(|()| format!("deleted {name}\n")),
        ["backups"] => Ok(app
            .store
            .backups()?
            .iter()
            .map(|name| format!("{name}\n"))
            .collect()),
        ["restore"] => app.restore(None),
        ["restore", backup] => app.restore(Some(backup)),
        _ => Err("unknown command; see mor-dock --help".into()),
    }
}

fn main() -> ExitCode {
    match run(std::env::args().skip(1)) {
        Ok(output) => {
            // A closed pipe is not worth a panic.
            let _ = std::io::stdout().write_all(output.as_bytes());
            ExitCode::SUCCESS
        }
        Err(error) => {
            let _ = writeln!(std::io::stderr(), "mor-dock: {error}");
            ExitCode::FAILURE
        }
    }
}
