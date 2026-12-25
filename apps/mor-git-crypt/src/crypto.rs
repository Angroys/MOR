// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

//! The git-crypt file format. All primitives come from the RustCrypto crates.
//!
//! An encrypted file is `"\0GITCRYPT\0"`, a 12 byte nonce, then the contents
//! under AES-256-CTR. The nonce is the start of HMAC-SHA1(contents), so
//! encryption is deterministic and the nonce doubles as an integrity check.
//! The last 4 bytes of the counter block are a big-endian block number.

use crate::error::{Error, Result};
use crate::key::Entry;
use aes::Aes256;
use ctr::Ctr32BE;
use ctr::cipher::{KeyIvInit, StreamCipher};
use hmac::{Hmac, KeyInit, Mac};
use sha1::Sha1;

pub const MAGIC: &[u8; 10] = b"\0GITCRYPT\0";
pub const NONCE_LEN: usize = 12;
pub const HEADER_LEN: usize = MAGIC.len() + NONCE_LEN;

/// git-crypt counts bytes in a `u32` and aborts when it wraps, so a file of
/// 4 GiB or more can never be read back by it. Refuse such files up front.
pub const MAX_FILE_LEN: u64 = u32::MAX as u64;

pub type Header = [u8; HEADER_LEN];

fn hmac(key: &Entry) -> Hmac<Sha1> {
    Hmac::new_from_slice(&key.hmac_key[..]).expect("HMAC accepts any key length")
}

fn cipher(key: &Entry, nonce: &[u8]) -> Ctr32BE<Aes256> {
    let mut iv = [0u8; 16];
    iv[..NONCE_LEN].copy_from_slice(nonce);
    Ctr32BE::<Aes256>::new_from_slices(&key.aes_key[..], &iv).expect("fixed key and IV lengths")
}

/// Encrypts `data` in place and returns the header to write before it.
pub fn encrypt(key: &Entry, data: &mut [u8]) -> Header {
    let mut mac = hmac(key);
    mac.update(data);
    let digest = mac.finalize().into_bytes();

    let mut header = [0u8; HEADER_LEN];
    header[..MAGIC.len()].copy_from_slice(MAGIC);
    header[MAGIC.len()..].copy_from_slice(&digest[..NONCE_LEN]);
    cipher(key, &header[MAGIC.len()..]).apply_keystream(data);
    header
}

pub struct Decryptor {
    cipher: Ctr32BE<Aes256>,
    mac: Hmac<Sha1>,
    nonce: [u8; NONCE_LEN],
    len: u64,
}

impl Decryptor {
    pub fn new(key: &Entry, header: &Header) -> Self {
        let mut nonce = [0u8; NONCE_LEN];
        nonce.copy_from_slice(&header[MAGIC.len()..]);
        Decryptor {
            cipher: cipher(key, &nonce),
            mac: hmac(key),
            nonce,
            len: 0,
        }
    }

    pub fn update(&mut self, data: &mut [u8]) -> Result<()> {
        self.len += data.len() as u64;
        if self.len > MAX_FILE_LEN {
            return Err(Error::Crypto("Too much data to decrypt securely".into()));
        }
        self.cipher.apply_keystream(data);
        self.mac.update(data);
        Ok(())
    }

    /// Compares the MAC with the nonce in constant time.
    pub fn verify(self) -> bool {
        self.mac.verify_truncated_left(&self.nonce).is_ok()
    }
}
