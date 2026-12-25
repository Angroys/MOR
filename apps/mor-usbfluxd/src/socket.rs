// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//
// Startup and shutdown rules derived from usbfluxd's main.c:
// Copyright (C) 2009 Hector Martin, Nikias Bassen, Paul Sladen
// Copyright (C) 2013-2014 Martin Szulecki
//! Ownership of the listening socket, including moving the original usbmuxd
//! socket out of the way and putting it back.

use crate::log;
use std::fs::{self, File, OpenOptions, Permissions};
use std::io::ErrorKind;
use std::os::fd::AsRawFd;
use std::os::unix::fs::{FileTypeExt, MetadataExt, OpenOptionsExt, PermissionsExt};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum State {
    Missing,
    /// A socket nobody is listening on.
    Stale,
    Live,
}

fn inspect(path: &Path) -> Result<State, String> {
    match fs::symlink_metadata(path) {
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(State::Missing),
        Err(e) => Err(format!("cannot inspect {}: {e}", path.display())),
        Ok(meta) if !meta.file_type().is_socket() => Err(format!(
            "{} exists but is not a socket; refusing to touch it",
            path.display()
        )),
        Ok(_) => match connect(path) {
            Ok(_) => Ok(State::Live),
            Err(e) if e.kind() == ErrorKind::ConnectionRefused => Ok(State::Stale),
            Err(e) if e.kind() == ErrorKind::NotFound => Ok(State::Missing),
            // Permission problems and the like say nothing about staleness.
            Err(e) => Err(format!("cannot connect to {}: {e}", path.display())),
        },
    }
}

/// macOS also refuses connections while a live listener's backlog is full, so
/// a socket only counts as stale after several refusals.
fn connect(path: &Path) -> std::io::Result<UnixStream> {
    for _ in 0..5 {
        match UnixStream::connect(path) {
            Err(e) if e.kind() == ErrorKind::ConnectionRefused => {
                std::thread::sleep(std::time::Duration::from_millis(50));
            }
            other => return other,
        }
    }
    UnixStream::connect(path)
}

fn identity(path: &Path) -> Option<(u64, u64)> {
    fs::symlink_metadata(path).ok().map(|m| (m.dev(), m.ino()))
}

fn rename(from: &Path, to: &Path) -> Result<(), String> {
    fs::rename(from, to)
        .map_err(|e| format!("cannot rename {} to {}: {e}", from.display(), to.display()))
}

fn lock(moved: &Path) -> Result<File, String> {
    let mut path = moved.as_os_str().to_owned();
    path.push(".lock");
    let file = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(false)
        .mode(0o600)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&path)
        .map_err(|e| format!("cannot open {}: {e}", Path::new(&path).display()))?;
    // SAFETY: flock on an open descriptor has no memory effects.
    if unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } != 0 {
        return Err("another mor-usbfluxd is already managing this socket".into());
    }
    Ok(file)
}

/// The listening socket's place in the file system. Dropping it removes the
/// socket and restores the original one, also on errors and panics.
#[derive(Debug)]
pub struct Claim {
    socket: PathBuf,
    /// Where the original socket was moved, if it was.
    moved: Option<PathBuf>,
    bound: Option<(u64, u64)>,
    _lock: Option<File>,
}

impl Claim {
    /// Listens on `socket`, which must not be in use.
    pub fn listen(socket: &Path) -> Result<(Self, UnixListener), String> {
        if inspect(socket)? == State::Live {
            return Err(format!(
                "{} is in use; choose another --socket, or use --replace-socket to take it over",
                socket.display()
            ));
        }
        let mut claim = Self {
            socket: socket.into(),
            moved: None,
            bound: None,
            _lock: None,
        };
        let listener = claim.bind()?;
        Ok((claim, listener))
    }

    /// Renames the live socket at `socket` to `moved` and listens in its place.
    /// Picks up a socket left at `moved` by an instance that was killed.
    pub fn replace(
        socket: &Path,
        moved: &Path,
        allow_missing: bool,
    ) -> Result<(Self, UnixListener), String> {
        let lock = lock(moved)?;
        let mut claim = Self {
            socket: socket.into(),
            moved: None,
            bound: None,
            _lock: Some(lock),
        };
        match (inspect(moved)?, inspect(socket)?) {
            (State::Live, State::Live) => {
                return Err(format!(
                    "both {} and {} are in use: another usbfluxd is running, or usbmuxd was restarted",
                    socket.display(),
                    moved.display()
                ));
            }
            (State::Live, _) => {
                log!(
                    NOTICE,
                    "using the original socket left at {}",
                    moved.display()
                );
                claim.moved = Some(moved.into());
            }
            (_, State::Live) => {
                // Replaces a stale socket at `moved`, if any.
                rename(socket, moved)?;
                claim.moved = Some(moved.into());
                log!(INFO, "moved {} to {}", socket.display(), moved.display());
            }
            _ if allow_missing => {
                log!(
                    NOTICE,
                    "no usbmuxd at {}; continuing without it",
                    socket.display()
                );
            }
            _ => return Err(format!("no usbmuxd is listening on {}", socket.display())),
        }
        let listener = claim.bind()?;
        // The system socket is open to every user, so its replacement must be.
        fs::set_permissions(socket, Permissions::from_mode(0o666))
            .map_err(|e| format!("cannot set permissions of {}: {e}", socket.display()))?;
        Ok((claim, listener))
    }

    pub fn moved(&self) -> Option<&Path> {
        self.moved.as_deref()
    }

    fn bind(&mut self) -> Result<UnixListener, String> {
        // Callers have established that anything here is a stale socket.
        match fs::remove_file(&self.socket) {
            Err(e) if e.kind() != ErrorKind::NotFound => {
                return Err(format!(
                    "cannot remove stale {}: {e}",
                    self.socket.display()
                ));
            }
            _ => {}
        }
        let listener = UnixListener::bind(&self.socket)
            .map_err(|e| format!("cannot listen on {}: {e}", self.socket.display()))?;
        self.bound = identity(&self.socket);
        Ok(listener)
    }

    fn release(&self) -> Result<(), String> {
        let current = identity(&self.socket);
        let ours = current.is_some() && current == self.bound;
        let Some(moved) = &self.moved else {
            if ours {
                fs::remove_file(&self.socket).map_err(|e| e.to_string())?;
            }
            return Ok(());
        };
        if !ours && matches!(inspect(&self.socket), Ok(State::Live) | Err(_)) {
            return Err(format!(
                "{} now belongs to another program; left the original at {}",
                self.socket.display(),
                moved.display()
            ));
        }
        rename(moved, &self.socket)?;
        log!(INFO, "restored {}", self.socket.display());
        Ok(())
    }
}

impl Drop for Claim {
    fn drop(&mut self) {
        if let Err(e) = self.release() {
            log!(FATAL, "could not restore the original socket: {e}");
        }
    }
}

/// Puts back a socket left at `moved` by an instance that was killed.
/// Returns false if there was nothing to do.
pub fn restore(socket: &Path, moved: &Path) -> Result<bool, String> {
    let _lock = lock(moved)?;
    match (inspect(moved)?, inspect(socket)?) {
        (State::Live, State::Live) => Err(format!(
            "both {} and {} are in use; not changing anything",
            socket.display(),
            moved.display()
        )),
        (State::Live, _) => rename(moved, socket).map(|()| true),
        _ => Ok(false),
    }
}
