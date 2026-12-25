// SPDX-License-Identifier: GPL-3.0-or-later

//! What a Dock layout is, and when one is safe to apply. Nothing here touches the system.

use std::fmt;
use std::path::PathBuf;

use plist::{Dictionary, Value};

pub const APPS: &str = "persistent-apps";
pub const OTHERS: &str = "persistent-others";
const FORMAT_KEY: &str = "mor-dock-format";
const FORMAT: u64 = 1;
/// Far beyond any usable Dock; protects against damaged files.
const MAX_TILES: usize = 500;

/// The two lists that make up a Dock, exactly as the Dock stores them. A missing list
/// stays missing, so that a backup restores the original state.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Layout {
    pub apps: Option<Vec<Value>>,
    pub others: Option<Vec<Value>>,
}

#[derive(Debug, PartialEq)]
pub enum Problem {
    /// The Dock could not use this at all.
    Invalid(String),
    /// Well formed, but these items are no longer on this Mac.
    Missing(Vec<String>),
}

impl fmt::Display for Problem {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Invalid(why) => f.write_str(why),
            Self::Missing(items) => write!(f, "not found on this Mac: {}", items.join(", ")),
        }
    }
}

fn dictionary<'a>(value: &'a Value, key: &str) -> Option<&'a Dictionary> {
    value.as_dictionary()?.get(key)?.as_dictionary()
}

fn text<'a>(dictionary: &'a Dictionary, key: &str) -> Option<&'a str> {
    dictionary.get(key)?.as_string().filter(|s| !s.is_empty())
}

fn kind(tile: &Value) -> Option<&str> {
    text(tile.as_dictionary()?, "tile-type")
}

fn is_spacer(kind: &str) -> bool {
    matches!(
        kind,
        "spacer-tile" | "small-spacer-tile" | "flex-spacer-tile"
    )
}

/// Where a tile points: a file or web address, or nothing for a spacer.
fn target(tile: &Value) -> Option<&str> {
    let data = dictionary(tile, "tile-data")?;
    let link = if kind(tile) == Some("url-tile") {
        "url"
    } else {
        "file-data"
    };
    text(data.get(link)?.as_dictionary()?, "_CFURLString")
}

/// The local path of a target that is a file URL or a plain path.
fn local_path(target: &str) -> Option<PathBuf> {
    if target.starts_with('/') {
        return Some(target.into());
    }
    let rest = target.strip_prefix("file://")?;
    let path = &rest[rest.find('/')?..];
    let mut bytes = Vec::with_capacity(path.len());
    let mut input = path.bytes();
    while let Some(byte) = input.next() {
        if byte != b'%' {
            bytes.push(byte);
            continue;
        }
        let mut digit = || char::from(input.next()?).to_digit(16);
        bytes.push((digit()? * 16 + digit()?) as u8);
    }
    String::from_utf8(bytes).ok().map(PathBuf::from)
}

pub fn label(tile: &Value) -> String {
    if kind(tile).is_some_and(is_spacer) {
        return "(space)".into();
    }
    dictionary(tile, "tile-data")
        .and_then(|data| text(data, "file-label").or_else(|| text(data, "label")))
        .or_else(|| target(tile))
        .unwrap_or("(unnamed)")
        .to_owned()
}

impl Layout {
    /// Checks the structure of every tile. `exists` decides whether a path is present.
    pub fn check(&self, exists: impl Fn(&PathBuf) -> bool) -> Result<(), Problem> {
        self.check_structure().map_err(Problem::Invalid)?;
        let missing: Vec<_> = self
            .tiles()
            .filter(|tile| {
                target(tile)
                    .and_then(local_path)
                    .is_some_and(|path| !exists(&path))
            })
            .map(label)
            .collect();
        if missing.is_empty() {
            Ok(())
        } else {
            Err(Problem::Missing(missing))
        }
    }

    fn check_structure(&self) -> Result<(), String> {
        let count = self.tiles().count();
        if count == 0 {
            return Err("the layout is empty, which would clear the Dock".into());
        }
        if count > MAX_TILES {
            return Err(format!(
                "the layout has {count} items, more than {MAX_TILES}"
            ));
        }
        for (name, tiles) in [(APPS, &self.apps), (OTHERS, &self.others)] {
            for (i, tile) in tiles.iter().flatten().enumerate() {
                let fail = |why: &str| Err(format!("{name} item {}: {why}", i + 1));
                let Some(kind) = kind(tile) else {
                    return fail("has no tile type");
                };
                if is_spacer(kind) {
                    continue;
                }
                let known = kind == "file-tile"
                    || (name == OTHERS && matches!(kind, "directory-tile" | "url-tile"));
                if !known {
                    return fail(&format!("unexpected tile type {kind}"));
                }
                let Some(target) = target(tile) else {
                    return fail("points to nothing");
                };
                if kind != "url-tile" && local_path(target).is_none() {
                    return fail("does not point to a file");
                }
            }
        }
        Ok(())
    }

    pub fn tiles(&self) -> impl Iterator<Item = &Value> {
        self.apps.iter().chain(&self.others).flatten()
    }

    /// Whether both show the same items in the same order. The Dock rewrites dates and
    /// bookmarks inside its tiles, so plain equality would soon fail.
    pub fn looks_like(&self, other: &Self) -> bool {
        fn shape(tiles: &Option<Vec<Value>>) -> Vec<(Option<&str>, Option<&str>)> {
            tiles
                .iter()
                .flatten()
                .map(|tile| (kind(tile), target(tile)))
                .collect()
        }
        shape(&self.apps) == shape(&other.apps) && shape(&self.others) == shape(&other.others)
    }

    pub fn to_file(&self) -> Value {
        let mut root = Dictionary::new();
        root.insert(FORMAT_KEY.into(), Value::from(FORMAT));
        for (name, tiles) in [(APPS, &self.apps), (OTHERS, &self.others)] {
            if let Some(tiles) = tiles {
                root.insert(name.into(), Value::Array(tiles.clone()));
            }
        }
        Value::Dictionary(root)
    }

    pub fn from_file(value: Value) -> Result<Self, String> {
        let mut root = value.into_dictionary().ok_or("not a mor-dock file")?;
        match root.get(FORMAT_KEY).and_then(Value::as_unsigned_integer) {
            Some(FORMAT) => {}
            Some(other) => return Err(format!("made by a newer mor-dock (format {other})")),
            None => return Err("not a mor-dock file".into()),
        }
        let mut list = |name: &str| match root.remove(name) {
            None => Ok(None),
            Some(Value::Array(tiles)) => Ok(Some(tiles)),
            Some(_) => Err(format!("{name} is not a list")),
        };
        Ok(Self {
            apps: list(APPS)?,
            others: list(OTHERS)?,
        })
    }
}

#[cfg(test)]
pub mod tests {
    use super::*;

    pub fn tile(kind: &str, name: &str, url: &str) -> Value {
        let mut link = Dictionary::new();
        link.insert("_CFURLString".into(), url.into());
        link.insert("_CFURLStringType".into(), Value::from(15_u64));
        let mut data = Dictionary::new();
        let is_url = kind == "url-tile";
        data.insert(
            if is_url { "url" } else { "file-data" }.into(),
            Value::Dictionary(link),
        );
        data.insert(
            if is_url { "label" } else { "file-label" }.into(),
            name.into(),
        );
        data.insert("book".into(), Value::Data(vec![0, 1, 254, 255]));
        let mut root = Dictionary::new();
        root.insert("GUID".into(), Value::from(3_677_963_928_u64));
        root.insert("tile-type".into(), kind.into());
        root.insert("tile-data".into(), Value::Dictionary(data));
        Value::Dictionary(root)
    }

    pub fn app(name: &str) -> Value {
        tile(
            "file-tile",
            name,
            &format!("file:///Applications/{name}.app/"),
        )
    }

    pub fn layout(names: &[&str]) -> Layout {
        Layout {
            apps: Some(names.iter().map(|n| app(n)).collect()),
            others: Some(vec![tile(
                "directory-tile",
                "Folder",
                "file:///private/tmp/",
            )]),
        }
    }

    fn spacer() -> Value {
        let mut root = Dictionary::new();
        root.insert("tile-type".into(), "spacer-tile".into());
        Value::Dictionary(root)
    }

    fn invalid(layout: &Layout) -> bool {
        matches!(layout.check(|_| true), Err(Problem::Invalid(_)))
    }

    #[test]
    fn accepts_apps_folders_links_and_spacers() {
        let mut good = layout(&["One", "Two"]);
        good.apps.as_mut().unwrap().push(spacer());
        good.others
            .as_mut()
            .unwrap()
            .push(tile("url-tile", "Site", "https://example.com"));
        assert_eq!(good.check(|_| true), Ok(()));
    }

    #[test]
    fn rejects_layouts_the_dock_cannot_use() {
        let with = |tile| Layout {
            apps: Some(vec![tile]),
            others: None,
        };
        assert!(invalid(&Layout::default()));
        assert!(invalid(&Layout {
            apps: Some(vec![]),
            others: Some(vec![])
        }));
        assert!(invalid(&with(Value::from("text"))));
        assert!(invalid(&with(Value::Dictionary(Dictionary::new()))));
        assert!(invalid(&with(tile("mystery-tile", "A", "file:///A/"))));
        assert!(
            invalid(&with(tile("directory-tile", "A", "file:///A/"))),
            "folder among apps"
        );
        assert!(invalid(&with(tile("file-tile", "A", ""))));
        assert!(invalid(&with(tile(
            "file-tile",
            "A",
            "https://example.com"
        ))));
        assert!(invalid(&with(tile("file-tile", "A", "file:///%zz"))));
        assert!(invalid(&Layout {
            apps: Some(vec![spacer(); MAX_TILES + 1]),
            others: None
        }));
    }

    #[test]
    fn names_items_that_are_gone() {
        let result = layout(&["Here", "Gone"]).check(|path| !path.ends_with("Gone.app"));
        assert_eq!(result, Err(Problem::Missing(vec!["Gone".into()])));
    }

    #[test]
    fn decodes_file_urls() {
        let path = |url| local_path(url);
        assert_eq!(
            path("file:///A%20b/%C3%A9.app/"),
            Some("/A b/é.app/".into())
        );
        assert_eq!(path("file://localhost/A"), Some("/A".into()));
        assert_eq!(path("/plain/path"), Some("/plain/path".into()));
        assert_eq!(path("file:///bad%2"), None);
        assert_eq!(path("https://example.com/"), None);
    }

    #[test]
    fn comparison_ignores_what_the_dock_rewrites() {
        let saved = layout(&["One", "Two"]);
        let mut current = saved.clone();
        let tile = current.apps.as_mut().unwrap()[0]
            .as_dictionary_mut()
            .unwrap();
        tile.insert("GUID".into(), Value::from(1_u64));
        assert!(saved != current && saved.looks_like(&current));
        assert!(!saved.looks_like(&layout(&["Two", "One"])));
    }

    #[test]
    fn file_round_trip_keeps_everything() {
        let mut original = layout(&["One"]);
        assert_eq!(Layout::from_file(original.to_file()), Ok(original.clone()));
        original.others = None;
        assert_eq!(Layout::from_file(original.to_file()), Ok(original));
    }

    #[test]
    fn foreign_files_are_refused() {
        assert!(Layout::from_file(Value::from("x")).is_err());
        assert!(Layout::from_file(Value::Dictionary(Dictionary::new())).is_err());
        let mut newer = layout(&["One"]).to_file();
        newer
            .as_dictionary_mut()
            .unwrap()
            .insert(FORMAT_KEY.into(), Value::from(2_u64));
        assert!(Layout::from_file(newer).is_err());
        let mut wrong = layout(&["One"]).to_file();
        wrong
            .as_dictionary_mut()
            .unwrap()
            .insert(APPS.into(), "x".into());
        assert!(Layout::from_file(wrong).is_err());
    }
}
