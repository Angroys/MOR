# Security and encryption

Use reviewed cryptography libraries and test vectors. A faster tool is not worth a weaker one.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [git-crypt](#git-crypt) | rebuild | small | none |
| [KeePassXC](#keepassxc) | skip | large | small |
| [Bitwarden desktop](#bitwarden-desktop) | rebuild | large | big |
| [1Password](#1password) | skip | not realistic | moderate |
| [age](#age) | contribute | small | none |
| [SOPS](#sops) | contribute | medium | none |
| [GnuPG](#gnupg) | contribute | large | none |
| [Cryptomator](#cryptomator) | contribute | large | moderate |

## git-crypt

Transparent encryption of files in Git.

- **Built with:** C++
- **Licence:** GPL-3.0-or-later
- **Source available:** yes, [AGWA/git-crypt](https://github.com/AGWA/git-crypt)
- **Rust alternative:** [Gitveil](https://github.com/lucatescari/gitveil) (GPL-3.0) says it is byte-compatible, but has almost no users yet
- **Feasibility:** small
- **Expected gain:** none; already native
- **Verdict:** rebuild. Small and easy to test byte for byte against the original. Compare with Gitveil before going further. A translation stays GPL-3.0-or-later.
- **In this repository:** started in [`apps/mor-git-crypt`](../../apps/mor-git-crypt)

## KeePassXC

Local password manager.

- **Built with:** C++, Qt
- **Licence:** GPL-2.0 or GPL-3.0
- **Source available:** yes, [keepassxreboot/keepassxc](https://github.com/keepassxreboot/keepassxc)
- **Rust alternative:** only very small Rust projects found
- **Feasibility:** large
- **Expected gain:** small; already native code
- **Verdict:** skip. Mature and trusted.

## Bitwarden desktop

Password manager.

- **Built with:** TypeScript, Electron 45
- **Licence:** GPL-3.0, with some code under the Bitwarden License
- **Source available:** yes, [bitwarden/clients](https://github.com/bitwarden/clients)
- **Rust alternative:** [rbw](https://github.com/doy/rbw) (command line; last push December 2025). [vaultwarden](https://github.com/dani-garcia/vaultwarden) (AGPL-3.0) is a Rust server
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. A small native client for Bitwarden-compatible servers. High stakes, so it needs an outside security review before real use.

## 1Password

Password manager.

- **Built with:** Rust core with an Electron interface
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** none for its service
- **Feasibility:** not realistic
- **Expected gain:** moderate; only the interface would change; the [core is Rust](https://1password.com/blog/1password-8-the-story-so-far)
- **Verdict:** skip. No public route for a full third-party client was verified.

## age

File encryption.

- **Built with:** Go
- **Licence:** BSD-3-Clause
- **Source available:** yes, [FiloSottile/age](https://github.com/FiloSottile/age)
- **Rust alternative:** [rage](https://github.com/str4d/rage) (Apache-2.0 and MIT)
- **Feasibility:** small
- **Expected gain:** none; already fast
- **Verdict:** contribute. rage uses the same format.

## SOPS

Encrypted config files.

- **Built with:** Go
- **Licence:** MPL-2.0
- **Source available:** yes, [getsops/sops](https://github.com/getsops/sops)
- **Rust alternative:** [fnox](https://github.com/jdx/fnox) (MIT) solves a similar problem differently
- **Feasibility:** medium
- **Expected gain:** none; short runs that wait on key services
- **Verdict:** contribute. fnox is active.

## GnuPG

OpenPGP encryption and signing.

- **Built with:** C
- **Licence:** GPL-3.0-or-later
- **Source available:** yes, [mirror](https://github.com/gpg/gnupg)
- **Rust alternative:** [Sequoia](https://gitlab.com/sequoia-pgp/sequoia) (LGPL-2.0-or-later)
- **Feasibility:** large
- **Expected gain:** none; already C
- **Verdict:** contribute. Sequoia is the established Rust OpenPGP project.

## Cryptomator

Encrypted cloud folders.

- **Built with:** Java
- **Licence:** GPL-3.0
- **Source available:** yes, [cryptomator/cryptomator](https://github.com/cryptomator/cryptomator)
- **Rust alternative:** [oxcrypt](https://github.com/agucova/oxcrypt) (MPL-2.0), one contributor
- **Feasibility:** large
- **Expected gain:** moderate; no Java runtime
- **Verdict:** contribute. The vault format is documented. Data loss is the main risk.
