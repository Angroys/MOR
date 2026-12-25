// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

use crate::crypto::{self, Decryptor, HEADER_LEN, Header, MAGIC, MAX_FILE_LEN};
use crate::error::{Error, Result};
use crate::key::{Entry, KeyFile, validate_key_name};
use crate::options::{self, Target};
use crate::{git, gpg, help};
use std::ffi::{OsStr, OsString};
use std::fs::{self, File};
use std::io::{self, ErrorKind, Read, Write};
use std::os::fd::AsFd;
use std::os::unix::ffi::OsStrExt;
use std::path::{Path, PathBuf};

const KEY_NAME: &[&str] = &["-k", "--key-name"];

/// Standard input and output without the standard library's buffering.
fn raw_stdin() -> io::Result<File> {
    Ok(io::stdin().as_fd().try_clone_to_owned()?.into())
}

fn raw_stdout() -> io::Result<File> {
    Ok(io::stdout().as_fd().try_clone_to_owned()?.into())
}

fn checked_key_name(name: &Option<OsString>) -> Result<Option<&str>> {
    let Some(name) = name else { return Ok(None) };
    // Anything that is not UTF-8 is not a legal name either.
    let name = name.to_str().unwrap_or("\0");
    validate_key_name(name).map_err(|reason| Error::General(reason.into()))?;
    Ok(Some(name))
}

fn internal_key_path(key_name: Option<&str>) -> Result<PathBuf> {
    Ok(git::internal_keys_path()?.join(key_name.unwrap_or("default")))
}

fn open_key_file(path: &OsStr) -> Result<File> {
    File::open(path)
        .map_err(|e| Error::General(format!("Unable to open key file: {}: {e}", path.display())))
}

fn load_internal_key(key_name: Option<&str>) -> Result<KeyFile> {
    let file = File::open(internal_key_path(key_name)?).map_err(|_| {
        Error::General(
            "Unable to open key file - have you unlocked/initialized this repository yet?".into(),
        )
    })?;
    KeyFile::load(file)
}

/// Writes the key, reporting any failure.
fn store_key(key_file: &KeyFile, path: &Path) -> bool {
    key_file
        .store_to_file(path)
        .inspect_err(|e| eprintln!("Error: {}: unable to write key file: {e}", path.display()))
        .is_ok()
}

fn install_key(key_file: &KeyFile) -> Result<bool> {
    let path = internal_key_path(key_file.name())?;
    create_parent(&path)?;
    Ok(store_key(key_file, &path))
}

fn create_parent(path: &Path) -> Result<()> {
    match path.parent() {
        Some(dir) => fs::create_dir_all(dir).map_err(|e| Error::system("mkdir", dir, e)),
        None => Ok(()),
    }
}

/// Parses the options of clean, smudge and diff. The latter takes a file name
/// (`operands` = 1), and all accept the pre-0.4 form with a legacy key file
/// in front. Returns `None` on a usage error.
fn plumbing_key(args: &[OsString], operands: usize) -> Result<Option<(KeyFile, &[OsString])>> {
    let (mut key_name, mut key_path) = (None, None);
    let rest = options::parse(
        &mut [
            (KEY_NAME, Target::Value(&mut key_name)),
            (&["--key-file"], Target::Value(&mut key_path)),
        ],
        args,
    )?;
    if rest.len() == operands + 1 && key_name.is_none() && key_path.is_none() {
        let key = KeyFile::load_legacy(open_key_file(&rest[0])?)?;
        return Ok(Some((key, &rest[1..])));
    }
    if rest.len() != operands {
        return Ok(None);
    }
    let key = match key_path {
        Some(path) => KeyFile::load(open_key_file(&path)?)?,
        None => load_internal_key(checked_key_name(&key_name)?)?,
    };
    Ok(Some((key, rest)))
}

/// Encrypts standard input to standard output.
pub fn clean(args: &[OsString]) -> Result<u8> {
    let Some((key_file, _)) = plumbing_key(args, 0)? else {
        eprintln!("Usage: mor-git-crypt clean [--key-name=NAME] [--key-file=PATH]");
        return Ok(2);
    };
    let Some(key) = key_file.latest() else {
        eprintln!("mor-git-crypt: error: key file is empty");
        return Ok(1);
    };

    // The nonce depends on the whole file, so it has to be read up front.
    let mut data = Vec::new();
    raw_stdin()?.take(MAX_FILE_LEN + 1).read_to_end(&mut data)?;
    if data.len() as u64 > MAX_FILE_LEN {
        eprintln!("mor-git-crypt: error: file too long to encrypt securely");
        return Ok(1);
    }
    let header = crypto::encrypt(key, &mut data);

    let mut out = raw_stdout()?;
    out.write_all(&header)?;
    out.write_all(&data)?;
    Ok(0)
}

/// Decrypts standard input to standard output.
pub fn smudge(args: &[OsString]) -> Result<u8> {
    let Some((key_file, _)) = plumbing_key(args, 0)? else {
        eprintln!("Usage: mor-git-crypt smudge [--key-name=NAME] [--key-file=PATH]");
        return Ok(2);
    };
    decrypt_to_stdout(&key_file, raw_stdin()?, || {
        eprint!(
            "\
mor-git-crypt: Warning: file not encrypted
mor-git-crypt: Run 'mor-git-crypt status' to make sure all files are properly encrypted.
mor-git-crypt: If 'mor-git-crypt status' reports no problems, then an older version of
mor-git-crypt: this file may be unencrypted in the repository's history.  If this
mor-git-crypt: file contains sensitive information, you can use 'git filter-branch'
mor-git-crypt: to remove its old versions from the history.
"
        )
    })
}

/// Decrypts a file for `git diff`.
pub fn diff(args: &[OsString]) -> Result<u8> {
    let Some((key_file, rest)) = plumbing_key(args, 1)? else {
        eprintln!("Usage: mor-git-crypt diff [--key-name=NAME] [--key-file=PATH] FILENAME");
        return Ok(2);
    };
    match File::open(&rest[0]) {
        Ok(file) => decrypt_to_stdout(&key_file, file, || ()),
        Err(e) => {
            let name = rest[0].display();
            eprintln!("mor-git-crypt: {name}: unable to open for reading: {e}");
            Ok(1)
        }
    }
}

/// Copies input that is not encrypted through unchanged.
fn decrypt_to_stdout(
    key_file: &KeyFile,
    mut input: File,
    warn_not_encrypted: impl FnOnce(),
) -> Result<u8> {
    let mut out = raw_stdout()?;
    let mut start = Vec::with_capacity(HEADER_LEN);
    (&mut input)
        .take(HEADER_LEN as u64)
        .read_to_end(&mut start)?;
    let header = match Header::try_from(&start[..]) {
        Ok(header) if header.starts_with(MAGIC) => header,
        _ => {
            warn_not_encrypted();
            out.write_all(&start)?;
            io::copy(&mut input, &mut out)?;
            return Ok(0);
        }
    };

    // The format does not record a key version; git-crypt always uses 0.
    let Some(key) = key_file.get(0) else {
        eprintln!(
            "mor-git-crypt: error: key version 0 not available - please unlock with the latest version of the key."
        );
        return Ok(1);
    };
    let mut decryptor = Decryptor::new(key, &header);
    let mut buf = vec![0u8; 256 * 1024];
    loop {
        let n = match input.read(&mut buf) {
            Ok(0) => break,
            Ok(n) => n,
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e) => return Err(e.into()),
        };
        decryptor.update(&mut buf[..n])?;
        out.write_all(&buf[..n])?;
    }
    if !decryptor.verify() {
        // The output is already written, but a non-zero exit status makes git
        // discard it.
        eprintln!("mor-git-crypt: error: encrypted file has been tampered with!");
        return Ok(1);
    }
    Ok(0)
}

pub fn init(args: &[OsString]) -> Result<u8> {
    let mut key_name = None;
    let rest = options::parse(&mut [(KEY_NAME, Target::Value(&mut key_name))], args)?;
    if key_name.is_none() && rest.len() == 1 {
        eprintln!("Warning: 'init' with a key file is deprecated as of git-crypt 0.4.");
        eprintln!("Please get in the habit of using 'mor-git-crypt unlock KEYFILE' instead.");
        return unlock(rest);
    }
    if !rest.is_empty() {
        eprintln!("Error: mor-git-crypt init takes no arguments");
        eprint!("{}", help::command("init").unwrap_or_default());
        return Ok(2);
    }
    let key_name = checked_key_name(&key_name)?;
    if internal_key_path(key_name)?.exists() {
        eprintln!("Error: this repository has already been initialized with git-crypt.");
        return Ok(1);
    }

    eprintln!("Generating key...");
    if !install_key(&KeyFile::generate(key_name)?)? {
        return Ok(1);
    }
    git::configure_filters(key_name)?;
    Ok(0)
}

pub fn unlock(args: &[OsString]) -> Result<u8> {
    // Files are checked out again below, which would destroy local changes.
    if !git::work_tree_is_clean()? {
        eprintln!("Error: Working directory not clean.");
        eprintln!(
            "Please commit your changes or 'git stash' them before running 'mor-git-crypt unlock'."
        );
        return Ok(1);
    }

    let mut key_files = Vec::new();
    for path in args {
        let name = path.display();
        let loaded = if path == "-" {
            KeyFile::load(raw_stdin()?)
        } else {
            match File::open(path) {
                Ok(file) => KeyFile::load(file),
                Err(e) => {
                    eprintln!("Error: {name}: unable to read key file: {e}");
                    return Ok(1);
                }
            }
        };
        match loaded {
            Ok(key_file) => key_files.push(key_file),
            Err(Error::Incompatible) => {
                eprintln!("Error: {name} is in an incompatible format");
                eprintln!("Please upgrade to a newer version of mor-git-crypt.");
                return Ok(1);
            }
            Err(Error::Malformed) => {
                eprintln!("Error: {name}: not a valid git-crypt key file");
                eprintln!("If this key was created prior to git-crypt 0.4, you need to migrate it");
                eprintln!(
                    "by running 'mor-git-crypt migrate-key /path/to/old_key /path/to/migrated_key'."
                );
                return Ok(1);
            }
            Err(e) => return Err(e),
        }
    }
    if args.is_empty() {
        let keys_path = git::repo_state_path()?.join("keys");
        key_files = decrypt_repo_keys(&gpg::list_secret_keys()?, &keys_path)?;
        if key_files.is_empty() {
            eprintln!("Error: no GPG secret key available to unlock this repository.");
            eprintln!(
                "To unlock with a shared symmetric key instead, specify the path to the symmetric key as an argument to 'mor-git-crypt unlock'."
            );
            return Ok(1);
        }
    }

    let mut encrypted_files = Vec::new();
    for key_file in &key_files {
        if !install_key(key_file)? {
            return Ok(1);
        }
        git::configure_filters(key_file.name())?;
        encrypted_files.extend(git::encrypted_files(key_file.name())?);
    }
    if !git::refresh(&encrypted_files)? {
        eprintln!("Error: 'git checkout' failed");
        eprintln!("git-crypt has been set up but existing encrypted files have not been decrypted");
        return Ok(1);
    }
    Ok(0)
}

pub fn lock(args: &[OsString]) -> Result<u8> {
    let (mut key_name, mut all, mut force) = (None, false, false);
    let rest = options::parse(
        &mut [
            (KEY_NAME, Target::Value(&mut key_name)),
            (&["-a", "--all"], Target::Flag(&mut all)),
            (&["-f", "--force"], Target::Flag(&mut force)),
        ],
        args,
    )?;
    if !rest.is_empty() {
        eprintln!("Error: mor-git-crypt lock takes no arguments");
        eprint!("{}", help::command("lock").unwrap_or_default());
        return Ok(2);
    }
    if all && key_name.is_some() {
        eprintln!("Error: -k and --all options are mutually exclusive");
        return Ok(2);
    }
    let key_name = checked_key_name(&key_name)?;

    // Always ask git, which also checks that this is a repository.
    if !git::work_tree_is_clean()? && !force {
        eprintln!("Error: Working directory not clean.");
        eprintln!(
            "Please commit your changes or 'git stash' them before running 'mor-git-crypt lock'."
        );
        eprintln!("Or, use 'mor-git-crypt lock --force' and possibly lose uncommitted changes.");
        return Ok(1);
    }

    let mut encrypted_files = Vec::new();
    let mut lock_key = |key_name: Option<&str>| -> Result<()> {
        let path = internal_key_path(key_name)?;
        match fs::remove_file(&path) {
            Err(e) if e.kind() != ErrorKind::NotFound => {
                return Err(Error::system("unlink", &path, e));
            }
            _ => {}
        }
        git::deconfigure_filters(key_name)?;
        encrypted_files.extend(git::encrypted_files(key_name)?);
        Ok(())
    };
    if all {
        for name in directory_contents(&git::internal_keys_path()?)? {
            match name.to_str() {
                Some("default") => lock_key(None)?,
                // Skip files such as .DS_Store, which are not keys.
                Some(name) if validate_key_name(name).is_ok() => lock_key(Some(name))?,
                _ => {}
            }
        }
    } else {
        if !internal_key_path(key_name)?.exists() {
            let with = key_name.map(|name| format!(" with key '{name}'"));
            eprintln!(
                "Error: this repository is already locked{}.",
                with.unwrap_or_default()
            );
            return Ok(1);
        }
        lock_key(key_name)?;
    }

    if !git::refresh(&encrypted_files)? {
        eprintln!("Error: 'git checkout' failed");
        eprintln!(
            "git-crypt has been locked up but existing decrypted files have not been encrypted"
        );
        return Ok(1);
    }
    Ok(0)
}

fn directory_contents(path: &Path) -> Result<Vec<OsString>> {
    let failed = |e| Error::system("opendir", path, e);
    let mut names = fs::read_dir(path)
        .map_err(failed)?
        .map(|entry| entry.map(|e| e.file_name()))
        .collect::<io::Result<Vec<_>>>()
        .map_err(failed)?;
    names.sort();
    Ok(names)
}

/// `KEYS_PATH/KEY_NAME/VERSION/FINGERPRINT.gpg`
fn gpg_key_path(
    keys_path: &Path,
    key_name: Option<&str>,
    version: u32,
    fingerprint: &OsStr,
) -> PathBuf {
    let mut file = fingerprint.to_owned();
    file.push(".gpg");
    keys_path
        .join(key_name.unwrap_or("default"))
        .join(version.to_string())
        .join(file)
}

fn decrypt_repo_keys(secret_keys: &[OsString], keys_path: &Path) -> Result<Vec<KeyFile>> {
    let mut key_files = Vec::new();
    if !keys_path.exists() {
        return Ok(key_files);
    }
    for dir in directory_contents(keys_path)? {
        let key_name = match dir.to_str() {
            Some("default") => None,
            Some(name) if validate_key_name(name).is_ok() => Some(name),
            _ => continue,
        };
        key_files.extend(decrypt_repo_key(key_name, secret_keys, keys_path)?);
    }
    Ok(key_files)
}

fn decrypt_repo_key(
    key_name: Option<&str>,
    secret_keys: &[OsString],
    keys_path: &Path,
) -> Result<Option<KeyFile>> {
    let malformed = |what| {
        Error::General(format!(
            "GPG-encrypted keyfile is malformed because it does not contain expected key {what}"
        ))
    };
    let mut gpg_error = None;
    for fingerprint in secret_keys {
        let path = gpg_key_path(keys_path, key_name, 0, fingerprint);
        if !path.exists() {
            continue;
        }
        let data = match gpg::decrypt_file(&path) {
            Ok(data) => data,
            Err(e @ Error::Gpg(_)) => {
                gpg_error = Some(e);
                continue;
            }
            Err(e) => return Err(e),
        };
        let decrypted = KeyFile::parse(&data)?;
        let entry = decrypted.get(0).ok_or_else(|| malformed("version"))?;
        if decrypted.name() != key_name {
            return Err(malformed("name"));
        }
        let mut key_file = KeyFile::new(key_name);
        key_file.add(entry.clone());
        return Ok(Some(key_file));
    }
    gpg_error.map_or(Ok(None), Err)
}

/// Encrypts the key to each collaborator and returns the files created.
fn encrypt_repo_key(
    key_name: Option<&str>,
    key: &Entry,
    collaborators: &[(OsString, bool)],
    keys_path: &Path,
) -> Result<Vec<PathBuf>> {
    let mut key_file = KeyFile::new(key_name);
    key_file.add(key.clone());
    let data = key_file.serialize();

    let mut new_files = Vec::new();
    for (fingerprint, trusted) in collaborators {
        let path = gpg_key_path(keys_path, key_name, key.version, fingerprint);
        if path.exists() {
            continue;
        }
        create_parent(&path)?;
        gpg::encrypt_to_file(&path, fingerprint, *trusted, &data)?;
        new_files.push(path);
    }
    Ok(new_files)
}

/// Keeps files in the state directory from being encrypted themselves.
const STATE_GITATTRIBUTES: &str = "\
# Do not edit this file.  To specify the files to encrypt, create your own
# .gitattributes file in the directory where your files are.
* !filter !diff
*.gpg binary
";

pub fn add_gpg_user(args: &[OsString]) -> Result<u8> {
    let (mut key_name, mut no_commit, mut trusted) = (None, false, false);
    let users = options::parse(
        &mut [
            (KEY_NAME, Target::Value(&mut key_name)),
            (&["-n", "--no-commit"], Target::Flag(&mut no_commit)),
            (&["--trusted"], Target::Flag(&mut trusted)),
        ],
        args,
    )?;
    if users.is_empty() {
        eprintln!("Error: no GPG user ID specified");
        eprint!("{}", help::command("add-gpg-user").unwrap_or_default());
        return Ok(2);
    }
    let key_name = checked_key_name(&key_name)?;

    let mut collaborators = Vec::new();
    for user in users {
        let mut keys = gpg::lookup_key(user)?;
        let name = user.display();
        match (keys.pop(), keys.is_empty()) {
            (Some(key), true) => {
                // Naming a key by its full fingerprint is proof enough.
                let full_fingerprint = user.as_bytes().starts_with(b"0x") && user.len() == 42;
                collaborators.push((key, trusted || full_fingerprint));
            }
            (None, _) => {
                eprintln!("Error: public key for '{name}' not found in your GPG keyring");
                return Ok(1);
            }
            (Some(_), false) => {
                eprintln!(
                    "Error: more than one public key matches '{name}' - please be more specific"
                );
                return Ok(1);
            }
        }
    }

    let key_file = load_internal_key(key_name)?;
    let Some(key) = key_file.latest() else {
        eprintln!("Error: key file is empty");
        return Ok(1);
    };
    let state_path = git::repo_state_path()?;
    let mut new_files = encrypt_repo_key(key_name, key, &collaborators, &state_path.join("keys"))?;

    let gitattributes = state_path.join(".gitattributes");
    if !gitattributes.exists() {
        if let Err(e) = fs::write(&gitattributes, STATE_GITATTRIBUTES) {
            eprintln!("Error: unable to write {}: {e}", gitattributes.display());
            return Ok(1);
        }
        new_files.push(gitattributes);
    }

    if new_files.is_empty() {
        return Ok(0);
    }
    if !git::add(&new_files) {
        eprintln!("Error: 'git add' failed");
        return Ok(1);
    }
    if !no_commit {
        let count = collaborators.len();
        let mut message = OsString::from(format!(
            "Add {count} git-crypt collaborator{}\n\nNew collaborators:\n\n",
            plural(count)
        ));
        for (fingerprint, _) in &collaborators {
            for (indent, text) in [
                ("    ", fingerprint),
                ("        ", &gpg::user_id(fingerprint)?),
            ] {
                message.push(indent);
                message.push(text);
                message.push("\n");
            }
        }
        if !git::commit(&message, &new_files) {
            eprintln!("Error: 'git commit' failed");
            return Ok(1);
        }
    }
    Ok(0)
}

fn plural(count: usize) -> &'static str {
    if count == 1 { "" } else { "s" }
}

/// Writes a key to a file, or to standard output for `-`.
fn write_key(key_file: &KeyFile, destination: &OsStr) -> Result<u8> {
    if destination == "-" {
        raw_stdout()?.write_all(&key_file.serialize())?;
        return Ok(0);
    }
    Ok(if store_key(key_file, Path::new(destination)) {
        0
    } else {
        1
    })
}

pub fn export_key(args: &[OsString]) -> Result<u8> {
    let mut key_name = None;
    let rest = options::parse(&mut [(KEY_NAME, Target::Value(&mut key_name))], args)?;
    let [destination] = rest else {
        eprintln!("Error: no filename specified");
        eprint!("{}", help::command("export-key").unwrap_or_default());
        return Ok(2);
    };
    write_key(
        &load_internal_key(checked_key_name(&key_name)?)?,
        destination,
    )
}

pub fn keygen(args: &[OsString]) -> Result<u8> {
    let [destination] = args else {
        eprintln!("Error: no filename specified");
        eprint!("{}", help::command("keygen").unwrap_or_default());
        return Ok(2);
    };
    if destination != "-" && Path::new(destination).exists() {
        eprintln!("{}: File already exists", destination.display());
        return Ok(1);
    }
    eprintln!("Generating key...");
    write_key(&KeyFile::generate(None)?, destination)
}

pub fn migrate_key(args: &[OsString]) -> Result<u8> {
    let [source, destination] = args else {
        eprintln!("Error: filenames not specified");
        eprint!("{}", help::command("migrate-key").unwrap_or_default());
        return Ok(2);
    };
    let name = source.display();
    let input = if source == "-" {
        raw_stdin()?
    } else {
        match File::open(source) {
            Ok(file) => file,
            Err(e) => {
                eprintln!("Error: {name}: unable to open for reading: {e}");
                return Ok(1);
            }
        }
    };
    match KeyFile::load_legacy(input) {
        Ok(key_file) => write_key(&key_file, destination),
        Err(Error::Malformed) => {
            eprintln!("Error: {name}: not a valid legacy git-crypt key file");
            Ok(1)
        }
        Err(e) => Err(e),
    }
}

pub fn status(args: &[OsString]) -> Result<u8> {
    let (mut repo_only, mut encrypted_only, mut unencrypted_only) = (false, false, false);
    let (mut fix, mut machine) = (false, false);
    let paths = options::parse(
        &mut [
            (&["-r"], Target::Flag(&mut repo_only)),
            (&["-e"], Target::Flag(&mut encrypted_only)),
            (&["-u"], Target::Flag(&mut unencrypted_only)),
            (&["-f", "--fix"], Target::Flag(&mut fix)),
            (&["-z"], Target::Flag(&mut machine)),
        ],
        args,
    )?;
    let filtered = encrypted_only || unencrypted_only;
    let conflict = if repo_only && filtered {
        Some("Error: -e and -u options cannot be used with -r")
    } else if repo_only && fix {
        Some("Error: -f option cannot be used with -r")
    } else if repo_only && !paths.is_empty() {
        Some("Error: filenames cannot be specified when -r is used")
    } else if encrypted_only && unencrypted_only {
        Some("Error: -e and -u options are mutually exclusive")
    } else if fix && filtered {
        Some("Error: -e and -u options cannot be used with -f")
    } else if machine {
        Some("Sorry, machine-parseable output is not yet implemented")
    } else {
        None
    };
    if let Some(message) = conflict {
        eprintln!("{message}");
        return Ok(2);
    }
    if repo_only {
        return Ok(0); // git-crypt has nothing to report here yet
    }

    let files = git::list_files(true, paths)?;
    let attributes = git::attributes(&files)?;
    let mut out = io::stdout().lock();
    let (mut attribute_errors, mut unencrypted_blobs) = (false, false);
    let (mut fixed, mut fix_errors) = (0, 0);

    for (file, attrs) in files.iter().zip(&attributes) {
        let name = file.name.display();
        let raw_name = file.name.as_bytes();
        if attrs.filter != b"git-crypt" && !attrs.filter.starts_with(b"git-crypt-") {
            if !fix && !encrypted_only {
                out.write_all(&[b"not encrypted: ", raw_name, b"\n"].concat())?;
            }
            continue;
        }

        let blob_is_unencrypted = match &file.object_id {
            Some(id) => !git::blob_is_encrypted(id)?,
            None => false,
        };
        if fix && blob_is_unencrypted {
            if !Path::new(&file.name).exists() {
                eprintln!(
                    "Error: {name}: cannot stage encrypted version because not present in working tree - please 'git rm' or 'git checkout' it"
                );
                fix_errors += 1;
                continue;
            }
            git::touch(&file.name)?;
            if !git::add(&[&file.name]) {
                return Err(Error::General("'git-add' failed".into()));
            }
            if git::staged_file_is_encrypted(&file.name)? {
                out.write_all(&[raw_name, b": staged encrypted version\n"].concat())?;
                fixed += 1;
            } else {
                eprintln!("Error: {name}: still unencrypted even after staging");
                fix_errors += 1;
            }
        } else if !fix && !unencrypted_only {
            let mut line = [b"    encrypted: ", raw_name].concat();
            if attrs.diff != attrs.filter {
                line.extend_from_slice(b" *** WARNING: diff=");
                line.extend_from_slice(&attrs.filter);
                line.extend_from_slice(b" attribute not set ***");
                attribute_errors = true;
            }
            if blob_is_unencrypted {
                line.extend_from_slice(
                    b" *** WARNING: staged/committed version is NOT ENCRYPTED! ***",
                );
                unencrypted_blobs = true;
            }
            line.push(b'\n');
            out.write_all(&line)?;
        }
    }

    if attribute_errors {
        out.write_all(
            b"
Warning: one or more files has a git-crypt filter attribute but not a
corresponding git-crypt diff attribute.  For proper 'git diff' operation
you should fix the .gitattributes file to specify the correct diff attribute.
Consult the git-crypt documentation for help.
",
        )?;
    }
    if unencrypted_blobs {
        out.write_all(
            b"
Warning: one or more files is marked for encryption via .gitattributes but
was staged and/or committed before the .gitattributes file was in effect.
Run 'mor-git-crypt status' with the '-f' option to stage an encrypted version.
",
        )?;
    }
    if fixed > 0 {
        writeln!(out, "Staged {fixed} encrypted file{}.", plural(fixed))?;
        writeln!(
            out,
            "Warning: if these files were previously committed, unencrypted versions still exist in the repository's history."
        )?;
    }
    if fix_errors > 0 {
        writeln!(
            out,
            "Unable to stage {fix_errors} file{}.",
            plural(fix_errors)
        )?;
    }
    Ok((attribute_errors || unencrypted_blobs || fix_errors > 0).into())
}
