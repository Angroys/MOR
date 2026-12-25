# mor-git-crypt

A Rust port of [git-crypt](https://github.com/AGWA/git-crypt) 0.8.0: chosen files are encrypted when committed and decrypted when checked out. It uses the same keys, encrypted files, `.git-crypt` directory and git attributes, so a repository made with either tool opens with the other.

**This port has had no independent security audit.** The ciphers come from the [RustCrypto](https://github.com/RustCrypto) crates, but the code around them has only been tested by its authors. Keep a backup of your keys.

## Usage

```sh
cargo build --release -p mor-git-crypt   # then put target/release/mor-git-crypt on your PATH

cd my-repo
mor-git-crypt init
echo 'secrets/** filter=git-crypt diff=git-crypt' >> .gitattributes
mor-git-crypt status                     # check before you commit
mor-git-crypt export-key ../my-repo.key  # back this up, never commit it
mor-git-crypt lock
mor-git-crypt unlock ../my-repo.key
```

Set up `.gitattributes` before adding the secret files. `add-gpg-user USER_ID` shares the key through GnuPG, after which that person runs `unlock` with no arguments. `mor-git-crypt help` lists the rest.

The git filter settings hold the path of the tool that ran `init` or `unlock`. To switch tools in an unlocked repository, run `lock` and then `unlock` with the other one.

## Differences from git-crypt

- `clean` holds the whole file in memory. git-crypt writes anything past 8 MiB, unencrypted, to a temporary file.
- Files of 4 GiB or more are refused before anything is written. git-crypt fails on them partway through.
- Key files are set to mode 0600 even when overwriting an existing file.
- File names that start with a space or contain glob characters are handled literally.
- `lock --all` skips files in the keys directory that are not valid key names.
- `status` looks up attributes with one git process instead of one per file. This needs git 1.8.5 or newer.
- Messages name `mor-git-crypt`, and some include the system's reason for a failure.

As in git-crypt, file names, sizes and commit messages are not encrypted, access cannot be revoked for past versions, and `rm-gpg-user`, `ls-gpg-users`, `refresh` and `status -z` are not implemented. A file that fails its integrity check is still written to standard output before the non-zero exit that makes git discard it.

Only macOS on Apple silicon has been tested.

## Tests

`cargo test -p mor-git-crypt` compares against the original, so it needs `git-crypt` on the `PATH` (`MOR_SKIP_INTEROP=1` skips that part). The automated GPG tests use a stub. Sharing a key and unlocking were also checked by hand with GnuPG 2.5.24, in both directions with the original.

## Speed

One 1 GiB file of random data on an Apple M4, input from a file and output to `/dev/null`, median of five alternating runs on a machine that was also doing other work:

| | git-crypt 0.8.0 (Homebrew) | mor-git-crypt | |
|---|---|---|---|
| clean (encrypt) | 20.6 s | 0.74 s | 28x |
| smudge (decrypt) | 22.3 s | 0.53 s | 42x |
| peak memory, clean | 20 MiB | 1028 MiB | |

The gain comes from the processor's AES and SHA-1 instructions and from larger buffers. For a 1 KiB file, starting the process dominates: 3.8 ms against 2.4 ms. Time spent in git itself is not included.

## Credit and license

git-crypt was designed and written by Andrew Ayer and its contributors. This port is a derived work under GPL-3.0-or-later. The option parser derives from a file under the MIT license, whose notice is kept in `src/options.rs`.
