// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

use std::ffi::OsStr;
use std::path::Path;
use std::{fmt, io};

#[derive(Debug)]
pub enum Error {
    General(String),
    Gpg(String),
    Crypto(String),
    System {
        action: &'static str,
        target: String,
        source: io::Error,
    },
    Option {
        name: String,
        message: &'static str,
    },
    /// The key file uses a format or a critical field we do not know.
    Incompatible,
    Malformed,
    Io(io::Error),
}

pub type Result<T> = std::result::Result<T, Error>;

impl Error {
    pub fn system(action: &'static str, target: impl AsRef<Path>, source: io::Error) -> Self {
        Error::System {
            action,
            target: target.as_ref().display().to_string(),
            source,
        }
    }

    pub fn option(name: &OsStr, message: &'static str) -> Self {
        Error::Option {
            name: name.to_string_lossy().into_owned(),
            message,
        }
    }
}

impl From<io::Error> for Error {
    fn from(e: io::Error) -> Self {
        Error::Io(e)
    }
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::General(m) => write!(f, "Error: {m}"),
            Error::Gpg(m) => write!(f, "GPG error: {m}"),
            Error::Crypto(m) => write!(f, "Crypto error: {m}"),
            Error::System {
                action,
                target,
                source,
            } => write!(f, "System error: {action}: {target}: {source}"),
            Error::Option { name, message } => write!(f, "Error: {name}: {message}"),
            Error::Incompatible => write!(
                f,
                "This repository contains an incompatible key file.  Please upgrade mor-git-crypt."
            ),
            Error::Malformed => write!(
                f,
                "This repository contains a malformed key file.  It may be corrupted."
            ),
            Error::Io(e) => write!(f, "I/O error: {e}"),
        }
    }
}
