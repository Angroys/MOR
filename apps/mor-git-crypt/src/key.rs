// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

//! The git-crypt key file format (version 2) and the headerless legacy format.

use crate::error::{Error, Result};
use std::collections::BTreeMap;
use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Write};
use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
use std::path::Path;
use zeroize::Zeroizing;

pub const AES_KEY_LEN: usize = 32;
pub const HMAC_KEY_LEN: usize = 64;

const PREAMBLE: &[u8; 12] = b"\0GITCRYPTKEY";
const FORMAT_VERSION: u32 = 2;
const KEY_NAME_MAX_LEN: usize = 128;
const MAX_FIELD_LEN: u32 = 1 << 20;
/// Real key files are under 1 KiB; this only stops us reading endless input.
const MAX_KEY_FILE_LEN: usize = 64 << 20;

const FIELD_END: u32 = 0;
const HEADER_FIELD_KEY_NAME: u32 = 1;
const KEY_FIELD_VERSION: u32 = 1;
const KEY_FIELD_AES_KEY: u32 = 3;
const KEY_FIELD_HMAC_KEY: u32 = 5;

/// One version of a key. Boxed so that moving it leaves no copies behind.
#[derive(Clone)]
pub struct Entry {
    pub version: u32,
    pub aes_key: Box<Zeroizing<[u8; AES_KEY_LEN]>>,
    pub hmac_key: Box<Zeroizing<[u8; HMAC_KEY_LEN]>>,
}

impl Entry {
    fn empty(version: u32) -> Self {
        Entry {
            version,
            aes_key: Box::new(Zeroizing::new([0; AES_KEY_LEN])),
            hmac_key: Box::new(Zeroizing::new([0; HMAC_KEY_LEN])),
        }
    }

    fn generate(version: u32) -> Result<Self> {
        let mut entry = Entry::empty(version);
        for buf in [&mut entry.aes_key[..], &mut entry.hmac_key[..]] {
            getrandom::fill(buf).map_err(|e| Error::Crypto(format!("random_bytes: {e}")))?;
        }
        Ok(entry)
    }

    fn parse(r: &mut Reader) -> Result<Self> {
        let mut entry = Entry::empty(0);
        loop {
            let id = r.be32()?;
            if id == FIELD_END {
                return Ok(entry);
            }
            let len = r.be32()?;
            match id {
                KEY_FIELD_VERSION if len == 4 => entry.version = r.be32()?,
                KEY_FIELD_AES_KEY if len as usize == AES_KEY_LEN => {
                    entry.aes_key.copy_from_slice(r.take(AES_KEY_LEN)?)
                }
                KEY_FIELD_HMAC_KEY if len as usize == HMAC_KEY_LEN => {
                    entry.hmac_key.copy_from_slice(r.take(HMAC_KEY_LEN)?)
                }
                KEY_FIELD_VERSION | KEY_FIELD_AES_KEY | KEY_FIELD_HMAC_KEY => {
                    return Err(Error::Malformed);
                }
                _ => r.skip_unknown(id, len)?,
            }
        }
    }
}

#[derive(Default)]
pub struct KeyFile {
    entries: BTreeMap<u32, Entry>,
    name: Option<String>,
}

impl KeyFile {
    pub fn new(name: Option<&str>) -> Self {
        KeyFile {
            entries: BTreeMap::new(),
            name: name.map(str::to_owned),
        }
    }

    pub fn generate(name: Option<&str>) -> Result<Self> {
        let mut key_file = KeyFile::new(name);
        key_file.add(Entry::generate(0)?);
        Ok(key_file)
    }

    pub fn name(&self) -> Option<&str> {
        self.name.as_deref()
    }

    pub fn latest(&self) -> Option<&Entry> {
        self.entries.values().next_back()
    }

    pub fn get(&self, version: u32) -> Option<&Entry> {
        self.entries.get(&version)
    }

    pub fn add(&mut self, entry: Entry) {
        self.entries.insert(entry.version, entry);
    }

    pub fn load(input: impl Read) -> Result<Self> {
        Self::parse(&read_secret(input)?)
    }

    pub fn load_legacy(input: impl Read) -> Result<Self> {
        Self::parse_legacy(&read_secret(input)?)
    }

    pub fn parse(data: &[u8]) -> Result<Self> {
        let mut r = Reader(data);
        if r.take(PREAMBLE.len())? != PREAMBLE {
            return Err(Error::Malformed);
        }
        if r.be32()? != FORMAT_VERSION {
            return Err(Error::Incompatible);
        }

        let mut key_file = KeyFile::default();
        loop {
            let id = r.be32()?;
            if id == FIELD_END {
                break;
            }
            let len = r.be32()?;
            if id == HEADER_FIELD_KEY_NAME {
                if len as usize > KEY_NAME_MAX_LEN {
                    return Err(Error::Malformed);
                }
                let name = std::str::from_utf8(r.take(len as usize)?)
                    .ok()
                    .filter(|name| validate_key_name(name).is_ok())
                    .ok_or(Error::Malformed)?;
                key_file.name = Some(name.to_owned());
            } else {
                r.skip_unknown(id, len)?;
            }
        }
        while !r.0.is_empty() {
            key_file.add(Entry::parse(&mut r)?);
        }
        Ok(key_file)
    }

    /// Legacy files are the two raw keys and nothing else.
    fn parse_legacy(data: &[u8]) -> Result<Self> {
        if data.len() != AES_KEY_LEN + HMAC_KEY_LEN {
            return Err(Error::Malformed);
        }
        let mut entry = Entry::empty(0);
        entry.aes_key.copy_from_slice(&data[..AES_KEY_LEN]);
        entry.hmac_key.copy_from_slice(&data[AES_KEY_LEN..]);
        let mut key_file = KeyFile::default();
        key_file.add(entry);
        Ok(key_file)
    }

    pub fn serialize(&self) -> Zeroizing<Vec<u8>> {
        // Reserve everything first: growing would leave unwiped copies.
        let capacity = 256 + KEY_NAME_MAX_LEN + self.entries.len() * 160;
        let mut out = Zeroizing::new(Vec::with_capacity(capacity));
        out.extend_from_slice(PREAMBLE);
        out.extend_from_slice(&FORMAT_VERSION.to_be_bytes());
        if let Some(name) = &self.name {
            put_field(&mut out, HEADER_FIELD_KEY_NAME, name.as_bytes());
        }
        out.extend_from_slice(&FIELD_END.to_be_bytes());
        // Newest first, as git-crypt orders them.
        for entry in self.entries.values().rev() {
            put_field(&mut out, KEY_FIELD_VERSION, &entry.version.to_be_bytes());
            put_field(&mut out, KEY_FIELD_AES_KEY, &entry.aes_key[..]);
            put_field(&mut out, KEY_FIELD_HMAC_KEY, &entry.hmac_key[..]);
            out.extend_from_slice(&FIELD_END.to_be_bytes());
        }
        debug_assert!(out.len() <= capacity);
        out
    }

    /// Writes the key readable by its owner only, even over an existing file.
    pub fn store_to_file(&self, path: &Path) -> io::Result<()> {
        let mut file: File = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .mode(0o600)
            .open(path)?;
        let meta = file.metadata()?;
        if meta.is_file() && meta.permissions().mode() & 0o077 != 0 {
            file.set_permissions(fs::Permissions::from_mode(0o600))?;
        }
        file.write_all(&self.serialize())
    }
}

fn put_field(out: &mut Vec<u8>, id: u32, value: &[u8]) {
    out.extend_from_slice(&id.to_be_bytes());
    out.extend_from_slice(&(value.len() as u32).to_be_bytes());
    out.extend_from_slice(value);
}

struct Reader<'a>(&'a [u8]);

impl<'a> Reader<'a> {
    fn take(&mut self, len: usize) -> Result<&'a [u8]> {
        let (head, tail) = self.0.split_at_checked(len).ok_or(Error::Malformed)?;
        self.0 = tail;
        Ok(head)
    }

    fn be32(&mut self) -> Result<u32> {
        let bytes = self.take(4)?;
        Ok(u32::from_be_bytes(bytes.try_into().expect("4 bytes")))
    }

    /// Odd field ids are critical, even ones may be ignored.
    fn skip_unknown(&mut self, id: u32, len: u32) -> Result<()> {
        if id & 1 == 1 {
            return Err(Error::Incompatible);
        }
        if len > MAX_FIELD_LEN {
            return Err(Error::Malformed);
        }
        self.take(len as usize).map(drop)
    }
}

/// `read_to_end`, but every buffer it outgrows is wiped.
pub fn read_secret(mut input: impl Read) -> Result<Zeroizing<Vec<u8>>> {
    let mut buf = Zeroizing::new(vec![0u8; 4096]);
    let mut len = 0;
    loop {
        if len == buf.len() {
            if len >= MAX_KEY_FILE_LEN {
                return Err(Error::Malformed);
            }
            let mut bigger = Zeroizing::new(vec![0u8; len * 2]);
            bigger[..len].copy_from_slice(&buf);
            buf = bigger;
        }
        match input.read(&mut buf[len..]) {
            Ok(0) => break,
            Ok(n) => len += n,
            Err(e) if e.kind() == io::ErrorKind::Interrupted => {}
            Err(e) => return Err(e.into()),
        }
    }
    buf.truncate(len);
    Ok(buf)
}

/// Key names end up in git config section names, so they are kept strict.
pub fn validate_key_name(name: &str) -> std::result::Result<(), &'static str> {
    if name.is_empty() {
        Err("Key name may not be empty")
    } else if name == "default" {
        Err("`default' is not a legal key name")
    } else if !name
        .bytes()
        .all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_')
    {
        Err("Key names may contain only A-Z, a-z, 0-9, '-', and '_'")
    } else if name.len() > KEY_NAME_MAX_LEN {
        Err("Key name is too long")
    } else {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn is_malformed(data: &[u8]) -> bool {
        matches!(KeyFile::parse(data), Err(Error::Malformed))
    }

    #[test]
    fn round_trip() {
        let mut key = KeyFile::generate(Some("team_a-1")).unwrap();
        key.add(Entry::generate(7).unwrap());
        let bytes = key.serialize();
        let back = KeyFile::parse(&bytes).unwrap();
        assert_eq!(back.name(), Some("team_a-1"));
        assert_eq!(back.latest().unwrap().version, 7);
        assert_eq!(*back.serialize(), *bytes);
    }

    #[test]
    fn rejects_damaged_files() {
        let bytes = KeyFile::generate(None).unwrap().serialize();
        for len in 0..bytes.len() {
            // A file cut right after its header is valid but holds no keys.
            if len != 20 {
                assert!(is_malformed(&bytes[..len]), "length {len}");
            }
        }
        let mut newer = bytes.to_vec();
        newer[15] = 3;
        assert!(matches!(KeyFile::parse(&newer), Err(Error::Incompatible)));
    }

    #[test]
    fn unknown_fields() {
        let mut head = [&PREAMBLE[..], &FORMAT_VERSION.to_be_bytes()].concat();
        let mut critical = head.clone();
        put_field(&mut critical, 9, b"x");
        assert!(matches!(
            KeyFile::parse(&critical),
            Err(Error::Incompatible)
        ));
        put_field(&mut head, 8, b"ignored");
        head.extend_from_slice(&[0; 4]);
        assert!(KeyFile::parse(&head).unwrap().latest().is_none());
    }

    #[test]
    fn key_names() {
        assert!(validate_key_name("ok-Name_1").is_ok());
        assert!(validate_key_name(&"a".repeat(128)).is_ok());
        for bad in ["", "default", "a b", "../x", "a\0b", "é", &"a".repeat(129)] {
            assert!(validate_key_name(bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn secrets_larger_than_one_buffer() {
        let data = vec![7u8; 10_000];
        assert_eq!(*read_secret(&data[..]).unwrap(), data);
    }
}
