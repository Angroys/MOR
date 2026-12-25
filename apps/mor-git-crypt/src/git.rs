// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

//! Everything we ask git to do.

use crate::error::{Error, Result};
use std::ffi::{OsStr, OsString};
use std::io::{ErrorKind, Write};
use std::os::unix::ffi::{OsStrExt, OsStringExt};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;

/// Paths per `git checkout`, to stay under the argument length limit.
const CHECKOUT_BATCH_SIZE: usize = 100;

/// Runs a command, returning its exit code (`None` if it could not be started
/// or was killed).
pub fn run(command: &mut Command) -> Option<i32> {
    match command.status() {
        Ok(status) => status.code(),
        Err(e) => report_spawn_failure(command, &e),
    }
}

/// Like [`run`], but also captures standard output.
pub fn capture(command: &mut Command) -> (Option<i32>, Vec<u8>) {
    let command = command.stdin(Stdio::inherit()).stderr(Stdio::inherit());
    match command.output() {
        Ok(output) => (output.status.code(), output.stdout),
        Err(e) => (report_spawn_failure(command, &e), Vec::new()),
    }
}

fn report_spawn_failure(command: &Command, e: &std::io::Error) -> Option<i32> {
    eprintln!("{}: {e}", command.get_program().display());
    None
}

fn git<S: AsRef<OsStr>>(args: impl IntoIterator<Item = S>) -> Command {
    let mut command = Command::new("git");
    command.args(args);
    command
}

/// For passing real file names, which must not be treated as glob patterns.
fn git_literal<S: AsRef<OsStr>>(args: impl IntoIterator<Item = S>) -> Command {
    let mut command = git(args);
    command.env("GIT_LITERAL_PATHSPECS", "1");
    command
}

fn not_a_repo(what: &str) -> Error {
    Error::General(format!("'git {what}' failed - is this a Git repository?"))
}

fn capture_ok(mut command: Command, what: &str) -> Result<Vec<u8>> {
    match capture(&mut command) {
        (Some(0), out) => Ok(out),
        _ => Err(not_a_repo(what)),
    }
}

fn first_line(out: Vec<u8>) -> OsString {
    let line = out.split(|&b| b == b'\n').next().unwrap_or_default();
    OsString::from_vec(line.to_vec())
}

/// The name of the git filter and diff driver for a key.
pub fn attribute_name(key_name: Option<&str>) -> String {
    match key_name {
        Some(name) => format!("git-crypt-{name}"),
        None => "git-crypt".into(),
    }
}

fn set_config(name: &str, value: &OsStr) -> Result<()> {
    let mut command = git(["config", name]);
    match run(command.arg(value)) {
        Some(0) => Ok(()),
        _ => Err(Error::General("'git config' failed".into())),
    }
}

fn has_config(name: &str) -> Result<bool> {
    match capture(&mut git(["config", "--get-all", name])).0 {
        Some(0) => Ok(true),
        Some(1) => Ok(false),
        _ => Err(Error::General("'git config' failed".into())),
    }
}

pub fn get_config(name: &str) -> Option<OsString> {
    match capture(&mut git(["config", "--get", name])) {
        (Some(0), out) => Some(first_line(out)),
        _ => None,
    }
}

fn remove_config_section(name: &str) -> Result<()> {
    match run(&mut git(["config", "--remove-section", name])) {
        Some(0) => Ok(()),
        _ => Err(Error::General("'git config' failed".into())),
    }
}

/// How git should call us back: the absolute path if we were started by path,
/// or the bare name if we were found through `$PATH`.
fn our_exe_path() -> Result<OsString> {
    let argv0 = std::env::args_os().next().unwrap_or_default();
    let bytes = argv0.as_bytes();
    if bytes.starts_with(b"/") || !bytes.contains(&b'/') {
        return Ok(argv0);
    }
    std::fs::canonicalize(&argv0)
        .map(PathBuf::into_os_string)
        .map_err(|e| Error::system("realpath", &argv0, e))
}

fn escape_shell_arg(arg: &OsStr) -> Vec<u8> {
    let mut out = vec![b'"'];
    for &c in arg.as_bytes() {
        if matches!(c, b'"' | b'\\' | b'$' | b'`') {
            out.push(b'\\');
        }
        out.push(c);
    }
    out.push(b'"');
    out
}

pub fn configure_filters(key_name: Option<&str>) -> Result<()> {
    let exe = escape_shell_arg(&our_exe_path()?);
    let name = attribute_name(key_name);
    let command = |verb: &str| {
        let mut value = exe.clone();
        value.extend_from_slice(format!(" {verb}").as_bytes());
        if let Some(key_name) = key_name {
            // Validated key names need no escaping.
            value.extend_from_slice(format!(" --key-name={key_name}").as_bytes());
        }
        OsString::from_vec(value)
    };
    set_config(&format!("filter.{name}.smudge"), &command("smudge"))?;
    set_config(&format!("filter.{name}.clean"), &command("clean"))?;
    set_config(&format!("filter.{name}.required"), OsStr::new("true"))?;
    set_config(&format!("diff.{name}.textconv"), &command("diff"))
}

pub fn deconfigure_filters(key_name: Option<&str>) -> Result<()> {
    let name = attribute_name(key_name);
    for item in ["smudge", "clean", "required"] {
        if has_config(&format!("filter.{name}.{item}"))? {
            remove_config_section(&format!("filter.{name}"))?;
            break;
        }
    }
    if has_config(&format!("diff.{name}.textconv"))? {
        remove_config_section(&format!("diff.{name}"))?;
    }
    Ok(())
}

/// Where the unlocked keys live, inside the git directory.
pub fn internal_keys_path() -> Result<PathBuf> {
    let out = capture_ok(git(["rev-parse", "--git-dir"]), "rev-parse --git-dir")?;
    Ok(PathBuf::from(first_line(out)).join("git-crypt/keys"))
}

/// The committed state directory, `.git-crypt` unless configured otherwise.
pub fn repo_state_path() -> Result<PathBuf> {
    let what = "rev-parse --show-toplevel";
    let top = first_line(capture_ok(git(["rev-parse", "--show-toplevel"]), what)?);
    if top.is_empty() {
        // Happens in a bare repository.
        return Err(Error::General(
            "Could not determine Git working tree - is this a non-bare repo?".into(),
        ));
    }
    let dir = get_config("git-crypt.repoStateDir").unwrap_or_else(|| ".git-crypt".into());
    // Always relative to the work tree, even if it starts with a slash.
    let mut path = top;
    path.push("/");
    path.push(dir);
    Ok(path.into())
}

fn path_to_top() -> Result<Option<OsString>> {
    let out = capture_ok(git(["rev-parse", "--show-cdup"]), "rev-parse --show-cdup")?;
    Ok(Some(first_line(out)).filter(|path| !path.is_empty()))
}

/// True if no tracked file has changes.
pub fn work_tree_is_clean() -> Result<bool> {
    let out = capture_ok(git(["status", "-uno", "--porcelain"]), "status")?;
    Ok(out.is_empty())
}

pub struct ListedFile {
    pub name: OsString,
    /// `None` for untracked files.
    pub object_id: Option<String>,
}

/// Regular files in the index, and untracked ones too if asked. Without
/// `paths` this covers the whole work tree.
pub fn list_files(untracked: bool, paths: &[OsString]) -> Result<Vec<ListedFile>> {
    let mut command = git(["ls-files", "-cstz"]);
    if untracked {
        command.args(["-o", "--exclude-standard"]);
    }
    command.arg("--");
    if paths.is_empty() {
        command.args(path_to_top()?);
    } else {
        command.args(paths);
    }
    let out = capture_ok(command, "ls-files")?;
    out.split(|&b| b == 0)
        .filter(|record| !record.is_empty())
        .filter_map(|record| parse_listed_file(record).transpose())
        .collect()
}

/// Parses `? NAME` or `TAG MODE OBJECT STAGE\tNAME`; `None` for symlinks and
/// submodules, which are never filtered.
fn parse_listed_file(record: &[u8]) -> Result<Option<ListedFile>> {
    let bad = || Error::General("unexpected output from 'git ls-files'".into());
    if let Some(name) = record.strip_prefix(b"? ") {
        return Ok(Some(ListedFile {
            name: OsStr::from_bytes(name).into(),
            object_id: None,
        }));
    }
    let tab = record.iter().position(|&b| b == b'\t').ok_or_else(bad)?;
    let info = std::str::from_utf8(&record[..tab]).map_err(|_| bad())?;
    let mut fields = info.split(' ').skip(1);
    let (mode, id) = fields.next().zip(fields.next()).ok_or_else(bad)?;
    let mode = u32::from_str_radix(mode, 8).map_err(|_| bad())?;
    if mode & 0o170000 != 0o100000 {
        return Ok(None);
    }
    Ok(Some(ListedFile {
        name: OsStr::from_bytes(&record[tab + 1..]).into(),
        object_id: Some(id.to_owned()),
    }))
}

#[derive(Default)]
pub struct Attributes {
    pub filter: Vec<u8>,
    pub diff: Vec<u8>,
}

/// Looks up the filter and diff attributes of every file with one git process.
pub fn attributes(files: &[ListedFile]) -> Result<Vec<Attributes>> {
    if files.is_empty() {
        return Ok(Vec::new());
    }
    let failed = || not_a_repo("check-attr");
    let mut child = git(["check-attr", "--stdin", "-z", "filter", "diff"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .map_err(|e| Error::system("spawn", "git", e))?;
    let mut stdin = child.stdin.take().expect("piped");
    let mut names = Vec::new();
    for file in files {
        names.extend_from_slice(file.name.as_bytes());
        names.push(0);
    }
    // Write from another thread, since git answers while still reading.
    let output = thread::scope(|scope| {
        scope.spawn(move || {
            // If git died, its exit status tells the story.
            let _ = stdin.write_all(&names);
        });
        child.wait_with_output()
    })?;
    if !output.status.success() {
        return Err(failed());
    }

    // NAME\0filter\0VALUE\0NAME\0diff\0VALUE\0 per file
    let fields: Vec<&[u8]> = output.stdout.split(|&b| b == 0).collect();
    let (records, _) = fields.as_chunks::<6>();
    if records.len() != files.len() {
        return Err(failed());
    }
    let value = |v: &[u8]| match v {
        b"unspecified" | b"unset" | b"set" => Vec::new(),
        v => v.to_vec(),
    };
    Ok(records
        .iter()
        .map(|r| Attributes {
            filter: value(r[2]),
            diff: value(r[5]),
        })
        .collect())
}

/// Names of the tracked files that belong to a key, relative to the current
/// directory.
pub fn encrypted_files(key_name: Option<&str>) -> Result<Vec<OsString>> {
    let files = list_files(false, &[])?;
    let attributes = attributes(&files)?;
    let wanted = attribute_name(key_name);
    Ok(files
        .into_iter()
        .zip(attributes)
        .filter(|(_, attrs)| attrs.filter == wanted.as_bytes())
        .map(|(file, _)| file.name)
        .collect())
}

pub fn blob_is_encrypted(object_id: &str) -> Result<bool> {
    let out = capture_ok(git(["cat-file", "blob", object_id]), "cat-file")?;
    Ok(out.starts_with(crate::crypto::MAGIC))
}

pub fn staged_file_is_encrypted(name: &OsStr) -> Result<bool> {
    let mut command = git_literal(["ls-files", "-cstz", "--"]);
    command.arg(name);
    let out = capture_ok(command, "ls-files")?;
    let record = out.split(|&b| b == 0).next().unwrap_or_default();
    if record.is_empty() {
        return Ok(false);
    }
    match parse_listed_file(record)?.and_then(|file| file.object_id) {
        Some(id) => blob_is_encrypted(&id),
        None => Ok(false),
    }
}

pub fn add<S: AsRef<OsStr>>(paths: &[S]) -> bool {
    run(git_literal(["add", "--"]).args(paths)) == Some(0)
}

pub fn commit(message: &OsStr, paths: &[PathBuf]) -> bool {
    let mut command = git_literal(["commit", "-m"]);
    run(command.arg(message).arg("--").args(paths)) == Some(0)
}

/// Checks files out again so that they pass through the current filters.
pub fn refresh(paths: &[OsString]) -> Result<bool> {
    // git skips files whose mtime has not changed, so touch them all first.
    for path in paths {
        touch(path)?;
    }
    Ok(paths
        .chunks(CHECKOUT_BATCH_SIZE)
        .all(|batch| run(git_literal(["checkout", "--"]).args(batch)) == Some(0)))
}

/// Sets the modification time to now. A missing file is not an error.
pub fn touch(path: &OsStr) -> Result<()> {
    use rustix::fs::{AtFlags, CWD, Timespec, Timestamps, UTIME_NOW, utimensat};
    let now = Timespec {
        tv_sec: 0,
        tv_nsec: UTIME_NOW,
    };
    let times = Timestamps {
        last_access: now,
        last_modification: now,
    };
    match utimensat(CWD, path, &times, AtFlags::empty()).map_err(std::io::Error::from) {
        Err(e) if e.kind() != ErrorKind::NotFound => Err(Error::system("utimes", path, e)),
        _ => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shell_escaping() {
        let escaped = escape_shell_arg(OsStr::new("/a b/$x`\"\\"));
        assert_eq!(escaped, br#""/a b/\$x\`\"\\""#);
    }

    #[test]
    fn listed_files() {
        let parse = |record: &[u8]| parse_listed_file(record).ok().unwrap();
        let file = parse(b"H 100644 abc 0\t odd\tname").unwrap();
        assert_eq!(file.name, " odd\tname");
        assert_eq!(file.object_id.as_deref(), Some("abc"));
        assert!(parse(b"? new").unwrap().object_id.is_none());
        assert!(parse(b"H 120000 abc 0\tlink").is_none());
        assert!(parse_listed_file(b"garbage").is_err());
    }
}
