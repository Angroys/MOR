//! Command line and JSON config.

use serde::Deserialize;
use std::{
    env,
    ffi::OsString,
    fs, io,
    path::{Path, PathBuf},
};

/// Used when no health script is given: the page has some content and is not Chrome's error page.
const DEFAULT_HEALTH: &str = "location.protocol !== 'chrome-error:' && !!document.body && document.body.childElementCount > 0";
const DEFAULT_CHROME: &str = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

pub const USAGE: &str = "\
Usage: mor-kiosk [URL] [options]

  --config FILE      JSON config (default: ~/.config/mor-kiosk/config.json)
  --engine NAME      auto, chrome or webkit; auto uses Chrome when it is installed
  --inject FILE      JavaScript to run once per page load
  --health FILE      JavaScript expression that is true while the page works
  --preview          Use an ordinary window on the main display, to try things out
  --list-displays    Print the connected displays and their hardware IDs, then exit";

#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Engine {
    #[default]
    Auto,
    Chrome,
    Webkit,
}

/// Hardware IDs, as shown by --list-displays. Whatever is left out matches anything.
#[derive(Clone, Debug, Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct DisplayMatch {
    vendor: Option<u32>,
    model: Option<u32>,
    serials: Vec<u32>,
}

#[derive(Clone, Copy, Debug)]
pub struct DisplayIds {
    pub builtin: bool,
    pub vendor: u32,
    pub model: u32,
    pub serial: u32,
}

impl DisplayMatch {
    /// The built-in panel is never used.
    pub fn matches(&self, d: &DisplayIds) -> bool {
        !d.builtin
            && self.vendor.is_none_or(|v| v == d.vendor)
            && self.model.is_none_or(|m| m == d.model)
            && (self.serials.is_empty() || self.serials.contains(&d.serial))
    }
}

#[derive(Debug, Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct File {
    url: Option<String>,
    engine: Engine,
    chrome: Option<PathBuf>,
    display: DisplayMatch,
    inject_script: Option<PathBuf>,
    health_script: Option<PathBuf>,
    screen_saver_on_lid_close: bool,
}

#[derive(Debug)]
pub struct Config {
    pub url: String,
    pub engine: Engine,
    pub chrome: PathBuf,
    pub display: DisplayMatch,
    pub inject: String,
    pub health: String,
    pub saver_on_lid_close: bool,
    pub preview: bool,
}

#[derive(Debug)]
pub enum Command {
    Run(Config),
    ListDisplays,
    Help,
}

fn read(path: &Path) -> Result<String, String> {
    fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))
}

pub fn parse(args: impl Iterator<Item = OsString>, home: &Path) -> Result<Command, String> {
    let (mut url, mut config, mut engine, mut inject, mut health) = (None, None, None, None, None);
    let mut preview = false;
    let mut args = args;
    while let Some(arg) = args.next() {
        let arg = arg.to_string_lossy().into_owned();
        let mut value = || args.next().ok_or(format!("{arg} needs a value"));
        match arg.as_str() {
            "-h" | "--help" => return Ok(Command::Help),
            "--list-displays" => return Ok(Command::ListDisplays),
            "--preview" => preview = true,
            "--config" => config = Some(PathBuf::from(value()?)),
            "--inject" => inject = Some(PathBuf::from(value()?)),
            "--health" => health = Some(PathBuf::from(value()?)),
            "--engine" => {
                engine = Some(match value()?.to_str() {
                    Some("auto") => Engine::Auto,
                    Some("chrome") => Engine::Chrome,
                    Some("webkit") => Engine::Webkit,
                    _ => return Err("--engine must be auto, chrome or webkit".into()),
                });
            }
            _ if arg.starts_with('-') || url.is_some() => return Err(format!("unknown argument: {arg}")),
            _ => url = Some(arg),
        }
    }

    let required = config.is_some();
    let path = config.unwrap_or_else(|| home.join(".config/mor-kiosk/config.json"));
    let file: File = match fs::read_to_string(&path) {
        Ok(text) => serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?,
        Err(e) if !required && e.kind() == io::ErrorKind::NotFound => File::default(),
        Err(e) => return Err(format!("{}: {e}", path.display())),
    };
    // Script paths in the config file are relative to that file.
    let beside = |p: PathBuf| path.parent().map_or(p.clone(), |dir| dir.join(&p));

    let url = url.or(file.url).ok_or("no URL given")?;
    if !["http", "https"].contains(&crate::site::origin(&url).map_or("", |o| o.scheme).to_ascii_lowercase().as_str()) {
        return Err(format!("not an http or https URL: {url}"));
    }
    let script = |p: Option<PathBuf>| p.map(|p| read(&p)).transpose();
    Ok(Command::Run(Config {
        url,
        engine: engine.unwrap_or(file.engine),
        chrome: file.chrome.unwrap_or_else(|| DEFAULT_CHROME.into()),
        display: file.display,
        inject: script(inject.or(file.inject_script.map(beside)))?.unwrap_or_default(),
        health: script(health.or(file.health_script.map(beside)))?.unwrap_or_else(|| DEFAULT_HEALTH.into()),
        saver_on_lid_close: file.screen_saver_on_lid_close,
        preview,
    }))
}

pub fn from_env() -> Result<Command, String> {
    parse(env::args_os().skip(1), &env::home_dir().unwrap_or_default())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(args: &[&str]) -> Result<Config, String> {
        match parse(args.iter().map(OsString::from), Path::new("/nonexistent"))? {
            Command::Run(c) => Ok(c),
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn command_line() {
        let c = run(&["http://a.test/", "--engine", "webkit", "--preview"]).unwrap();
        assert_eq!((c.url.as_str(), c.engine, c.preview), ("http://a.test/", Engine::Webkit, true));
        assert_eq!(c.health, DEFAULT_HEALTH);
        assert!(c.inject.is_empty() && !c.saver_on_lid_close);
        for bad in [&[][..], &["file:///etc/passwd"], &["a.test"], &["--engine", "x"], &["--config"], &["--config", "/nonexistent/x"], &["http://a.test", "b"]] {
            assert!(run(bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn example_config() {
        let example = concat!(env!("CARGO_MANIFEST_DIR"), "/examples/config.json");
        let c = run(&["--config", example, "https://b.test/"]).unwrap();
        assert_eq!(c.url, "https://b.test/", "the command line wins");
        assert!(c.inject.contains("cursor") && c.health.contains("querySelector"));
        let d = |builtin, model, serial| DisplayIds { builtin, vendor: 1234, model, serial };
        assert!(c.display.matches(&d(false, 5678, 2)));
        assert!(!c.display.matches(&d(false, 5678, 3)));
        assert!(!c.display.matches(&d(false, 1, 2)));
        assert!(!c.display.matches(&d(true, 5678, 2)));
        assert!(DisplayMatch::default().matches(&d(false, 1, 1)));
        assert!(!DisplayMatch::default().matches(&d(true, 1, 1)));
    }
}
