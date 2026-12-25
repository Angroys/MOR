// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

//! Everything we ask GnuPG to do.

use crate::error::{Error, Result};
use crate::git;
use crate::key::read_secret;
use std::ffi::{OsStr, OsString};
use std::io::Write;
use std::os::unix::ffi::OsStringExt;
use std::path::Path;
use std::process::{Command, Stdio};
use zeroize::Zeroizing;

fn gpg() -> Command {
    Command::new(git::get_config("gpg.program").unwrap_or_else(|| "gpg".into()))
}

/// Column 9 of a `--with-colons` line: the fingerprint or the user ID.
fn column_9(line: &[u8]) -> Result<OsString> {
    line.split(|&b| b == b':')
        .nth(9)
        .map(|column| OsString::from_vec(column.to_vec()))
        .ok_or_else(|| Error::Gpg("Malformed output from gpg".into()))
}

/// The user ID of a key, or an empty string if it is unknown.
pub fn user_id(fingerprint: &OsStr) -> Result<OsString> {
    let mut command = gpg();
    command.args([
        "--batch",
        "--with-colons",
        "--fixed-list-mode",
        "--list-keys",
    ]);
    let (code, out) = git::capture(command.arg(hex_id(fingerprint)));
    if code != Some(0) {
        return Ok(OsString::new());
    }
    out.split(|&b| b == b'\n')
        .find(|line| line.starts_with(b"uid:"))
        .map_or(Ok(OsString::new()), column_9)
}

/// Fingerprints of the public keys matching a query such as an email address.
pub fn lookup_key(query: &OsStr) -> Result<Vec<OsString>> {
    let mut command = gpg();
    command.args(["--batch", "--with-colons", "--fingerprint", "--list-keys"]);
    let (code, out) = git::capture(command.arg(query));
    if code != Some(0) {
        return Ok(Vec::new());
    }
    let mut fingerprints = Vec::new();
    let mut is_primary = false;
    for line in out.split(|&b| b == b'\n') {
        if line.starts_with(b"pub:") {
            is_primary = true;
        } else if line.starts_with(b"sub:") {
            is_primary = false;
        } else if is_primary && line.starts_with(b"fpr:") {
            fingerprints.push(column_9(line)?);
        }
    }
    Ok(fingerprints)
}

pub fn list_secret_keys() -> Result<Vec<OsString>> {
    let mut command = gpg();
    command.args([
        "--batch",
        "--with-colons",
        "--list-secret-keys",
        "--fingerprint",
    ]);
    let (code, out) = git::capture(&mut command);
    if code != Some(0) {
        return Err(Error::Gpg("gpg --list-secret-keys failed".into()));
    }
    out.split(|&b| b == b'\n')
        .filter(|line| line.starts_with(b"fpr:"))
        .map(column_9)
        .collect()
}

pub fn encrypt_to_file(path: &Path, recipient: &OsStr, trusted: bool, data: &[u8]) -> Result<()> {
    let failed = || Error::Gpg("Failed to encrypt".into());
    let mut command = gpg();
    command.arg("--batch");
    if trusted {
        command.args(["--trust-model", "always"]);
    }
    command.arg("-o").arg(path);
    command.arg("-r").arg(hex_id(recipient)).arg("-e");
    let mut child = command
        .stdin(Stdio::piped())
        .spawn()
        .map_err(|e| Error::system("spawn", command.get_program(), e))?;
    let written = child.stdin.take().expect("piped").write_all(data);
    if !child.wait()?.success() || written.is_err() {
        return Err(failed());
    }
    Ok(())
}

pub fn decrypt_file(path: &Path) -> Result<Zeroizing<Vec<u8>>> {
    let mut command = gpg();
    let mut child = command
        .args(["-q", "-d"])
        .arg(path)
        .stdout(Stdio::piped())
        .spawn()
        .map_err(|e| Error::system("spawn", command.get_program(), e))?;
    let data = read_secret(child.stdout.take().expect("piped"));
    if !child.wait()?.success() {
        return Err(Error::Gpg("Failed to decrypt".into()));
    }
    data
}

fn hex_id(fingerprint: &OsStr) -> OsString {
    let mut id = OsString::from("0x");
    id.push(fingerprint);
    id
}
