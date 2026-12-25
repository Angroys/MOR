// SPDX-License-Identifier: GPL-3.0-or-later
// Rust port of git-crypt, Copyright 2012-2015 Andrew Ayer.

mod commands;
mod crypto;
mod error;
mod git;
mod gpg;
mod help;
mod key;
mod options;

use error::{Error, Result};
use std::ffi::OsString;
use std::io::{self, Write};
use std::process::ExitCode;

const VERSION: &str = concat!(
    "mor-git-crypt ",
    env!("CARGO_PKG_VERSION"),
    " (compatible with git-crypt 0.8.0)"
);

fn main() -> ExitCode {
    let mut args = std::env::args_os();
    let argv0 = args.next().unwrap_or_default();
    let args: Vec<OsString> = args.collect();
    match run(&argv0.to_string_lossy(), &args) {
        Ok(code) => ExitCode::from(code),
        Err(e) => {
            eprintln!("mor-git-crypt: {e}");
            ExitCode::FAILURE
        }
    }
}

fn run(argv0: &str, mut args: &[OsString]) -> Result<u8> {
    if let Some(first) = args
        .first()
        .filter(|a| a.as_encoded_bytes().starts_with(b"-"))
    {
        match first.to_str() {
            Some("--help") => {
                eprint!("{}", help::usage(argv0));
                return Ok(0);
            }
            Some("--version") => {
                eprintln!("{VERSION}");
                return Ok(0);
            }
            Some("--") => args = &args[1..],
            _ => {
                eprintln!("{argv0}: {}: Unknown option", first.display());
                eprint!("{}", help::usage(argv0));
                return Ok(2);
            }
        }
    }
    let Some((command, args)) = args.split_first() else {
        eprint!("{}", help::usage(argv0));
        return Ok(2);
    };

    let command = command.to_string_lossy();
    let result = match &*command {
        "help" => return print_help(argv0, args),
        "version" => {
            writeln!(io::stdout(), "{VERSION}")?;
            Ok(0)
        }
        "init" => commands::init(args),
        "unlock" => commands::unlock(args),
        "lock" => commands::lock(args),
        "add-gpg-user" => commands::add_gpg_user(args),
        "export-key" => commands::export_key(args),
        "keygen" => commands::keygen(args),
        "migrate-key" => commands::migrate_key(args),
        "status" => commands::status(args),
        // Not implemented by git-crypt either.
        "rm-gpg-user" | "ls-gpg-users" | "refresh" => {
            eprintln!("Error: {command} is not yet implemented.");
            Ok(1)
        }
        // Plumbing, run by git.
        "clean" => commands::clean(args),
        "smudge" => commands::smudge(args),
        "diff" => commands::diff(args),
        _ => {
            eprintln!(
                "Error: '{command}' is not a mor-git-crypt command. See 'mor-git-crypt help'."
            );
            Ok(2)
        }
    };
    if let Err(e @ Error::Option { .. }) = result {
        eprintln!("mor-git-crypt: {e}");
        eprint!("{}", help::command(&command).unwrap_or_default());
        return Ok(2);
    }
    result
}

fn print_help(argv0: &str, args: &[OsString]) -> Result<u8> {
    let text = match args.first() {
        None => help::usage(argv0),
        Some(name) => match help::command(&name.to_string_lossy()) {
            Some(text) => text.to_owned(),
            None => {
                eprintln!(
                    "Error: '{}' is not a mor-git-crypt command. See 'mor-git-crypt help'.",
                    name.display()
                );
                return Ok(1);
            }
        },
    };
    io::stdout().write_all(text.as_bytes())?;
    Ok(0)
}
