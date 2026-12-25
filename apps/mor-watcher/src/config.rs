//! Optional JSON config: who and what machine to report, and names for your project folders.

use crate::identify::basename;
use serde::Deserialize;
use std::{env, fs, io, path::PathBuf};

#[derive(Debug, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Config {
    pub person: String,
    pub device: String,
    pub workspaces: Vec<Workspace>,
}

impl Default for Config {
    fn default() -> Self {
        Self { person: "Mac user".into(), device: "Mac mini".into(), workspaces: Vec::new() }
    }
}

/// Matches when the working directory contains one of these folders, ignoring case.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Workspace {
    /// Whole folder names.
    #[serde(default)]
    folders: Vec<String>,
    /// Starts of folder names, up to a word boundary: `ml` matches `ml-tools`, not `mlops`.
    #[serde(default)]
    prefixes: Vec<String>,
    name: String,
    #[serde(default = "default_tag")]
    tag: String,
}

fn default_tag() -> String {
    "main".into()
}

fn has_prefix_word(folder: &str, prefix: &str) -> bool {
    let word = |c: char| c.is_ascii_alphanumeric() || c == '_';
    folder.get(..prefix.len()).is_some_and(|p| p.eq_ignore_ascii_case(prefix))
        && prefix.chars().next_back().is_some_and(word) != folder[prefix.len()..].chars().next().is_some_and(word)
}

impl Workspace {
    fn matches(&self, path: &str) -> bool {
        path.split('/').skip(1).any(|part| {
            self.folders.iter().any(|f| part.eq_ignore_ascii_case(f))
                || self.prefixes.iter().any(|p| has_prefix_word(part, p))
        })
    }
}

impl Config {
    /// A missing file at the default location is fine; anything else wrong is an error.
    pub fn load(explicit: Option<PathBuf>) -> Result<Self, String> {
        let explicit = explicit.or_else(|| env::var_os("MOR_WATCHER_CONFIG").filter(|v| !v.is_empty()).map(PathBuf::from));
        let required = explicit.is_some();
        let Some(path) = explicit.or_else(|| Some(env::home_dir()?.join(".config/mor-watcher/config.json"))) else {
            return Ok(Self::default());
        };
        match fs::read_to_string(&path) {
            Ok(text) => serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display())),
            Err(e) if !required && e.kind() == io::ErrorKind::NotFound => Ok(Self::default()),
            Err(e) => Err(format!("{}: {e}", path.display())),
        }
    }

    pub fn workspace(&self, path: &str) -> (Option<String>, String) {
        if let Some(w) = self.workspaces.iter().find(|w| w.matches(path)) {
            return (Some(w.name.clone()), w.tag.clone());
        }
        let folder = basename(path);
        ((!folder.is_empty()).then(|| folder.to_owned()), default_tag())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn example_config_and_matching() {
        let c: Config = serde_json::from_str(include_str!("../examples/config.json")).unwrap();
        let name = |p: &str| {
            let (name, tag) = c.workspace(p);
            (name.unwrap_or_default(), tag)
        };
        assert_eq!(name("/u/Website/src"), ("Website".into(), "web".into()));
        assert_eq!(name("/u/website-old"), ("website-old".into(), "main".into()));
        assert_eq!(name("/u/ml-tools/x"), ("Research Lab".into(), "research".into()));
        assert_eq!(name("/u/mlops"), ("mlops".into(), "main".into()));
        assert_eq!(c.workspace("/").0, None);
        assert_eq!(c.workspace("").0, None);
    }

    #[test]
    fn typos_are_errors() {
        assert!(serde_json::from_str::<Config>(r#"{"persn":"x"}"#).is_err());
    }
}
