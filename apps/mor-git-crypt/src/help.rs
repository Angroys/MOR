// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

pub fn usage(argv0: &str) -> String {
    format!(
        "\
Usage: {argv0} COMMAND [ARGS ...]

Common commands:
  init                 generate a key and prepare repo to use git-crypt
  status               display which files are encrypted
  lock                 de-configure git-crypt and re-encrypt files in work tree

GPG commands:
  add-gpg-user USERID  add the user with the given GPG user ID as a collaborator
  unlock               decrypt this repo using the in-repo GPG-encrypted key

Symmetric key commands:
  export-key FILE      export this repo's symmetric key to the given file
  unlock KEYFILE       decrypt this repo using the given symmetric key

Legacy commands:
  init KEYFILE         alias for 'unlock KEYFILE'
  keygen KEYFILE       generate a git-crypt key in the given file
  migrate-key OLD NEW  migrate the legacy key file OLD to the new format in NEW

See 'mor-git-crypt help COMMAND' for more information on a specific command.
"
    )
}

pub fn command(name: &str) -> Option<&'static str> {
    Some(match name {
        "init" => {
            "\
Usage: mor-git-crypt init [OPTIONS]

    -k, --key-name KEYNAME      Initialize the given key, instead of the default

"
        }
        "unlock" => {
            "\
Usage: mor-git-crypt unlock
   or: mor-git-crypt unlock KEY_FILE ...
"
        }
        "lock" => {
            "\
Usage: mor-git-crypt lock [OPTIONS]

    -a, --all                Lock all keys, instead of just the default
    -k, --key-name KEYNAME   Lock the given key, instead of the default
    -f, --force              Lock even if unclean (you may lose uncommitted work)

"
        }
        "add-gpg-user" => {
            "\
Usage: mor-git-crypt add-gpg-user [OPTIONS] GPG_USER_ID ...

    -k, --key-name KEYNAME      Add GPG user to given key, instead of default
    -n, --no-commit             Don't automatically commit
    --trusted                   Assume the GPG user IDs are trusted

"
        }
        "export-key" => {
            "\
Usage: mor-git-crypt export-key [OPTIONS] FILENAME

    -k, --key-name KEYNAME      Export the given key, instead of the default

When FILENAME is -, export to standard out.
"
        }
        "keygen" => {
            "\
Usage: mor-git-crypt keygen FILENAME

When FILENAME is -, write to standard out.
"
        }
        "migrate-key" => {
            "\
Usage: mor-git-crypt migrate-key OLDFILENAME NEWFILENAME

Use - to read from standard in/write to standard out.
"
        }
        "status" => {
            "\
Usage: mor-git-crypt status [OPTIONS] [FILE ...]

    -e             Show encrypted files only
    -u             Show unencrypted files only
    -f, --fix      Fix problems with the repository

"
        }
        _ => return None,
    })
}
