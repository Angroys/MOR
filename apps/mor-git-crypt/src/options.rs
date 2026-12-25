// SPDX-License-Identifier: GPL-3.0-or-later AND MIT
//
// Rust port of git-crypt's parse_options.cpp, which carries this notice:
//
// Copyright 2014 Andrew Ayer
//
// Permission is hereby granted, free of charge, to any person obtaining a
// copy of this software and associated documentation files (the "Software"),
// to deal in the Software without restriction, including without limitation
// the rights to use, copy, modify, merge, publish, distribute, sublicense,
// and/or sell copies of the Software, and to permit persons to whom the
// Software is furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included
// in all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
// THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR
// OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
// ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
// OTHER DEALINGS IN THE SOFTWARE.
//
// Except as contained in this notice, the name(s) of the above copyright
// holders shall not be used in advertising or otherwise to promote the
// sale, use or other dealings in this Software without prior written
// authorization.

use crate::error::{Error, Result};
use std::ffi::{OsStr, OsString};
use std::os::unix::ffi::OsStrExt;

pub enum Target<'a> {
    Flag(&'a mut bool),
    Value(&'a mut Option<OsString>),
}

/// The spellings of one option, and where to store it.
pub type Opt<'a> = (&'static [&'static str], Target<'a>);

fn find<'t, 'a>(options: &'t mut [Opt<'a>], name: &OsStr) -> Result<&'t mut Target<'a>> {
    options
        .iter_mut()
        .find(|(names, _)| names.iter().any(|n| OsStr::new(n) == name))
        .map(|(_, target)| target)
        .ok_or_else(|| Error::option(name, "Invalid option"))
}

/// Parses leading options and returns the remaining arguments.
pub fn parse<'b>(options: &mut [Opt], args: &'b [OsString]) -> Result<&'b [OsString]> {
    let mut rest = args;
    while let [arg, tail @ ..] = rest {
        let bytes = arg.as_bytes();
        if bytes.first() != Some(&b'-') || bytes.len() == 1 {
            break;
        }
        rest = tail;
        if bytes == b"--" {
            break;
        }

        let mut next_value = |name: &OsStr| match rest {
            [value, tail @ ..] => {
                rest = tail;
                Ok(value.clone())
            }
            [] => Err(Error::option(name, "Option requires a value")),
        };

        if bytes.starts_with(b"--") {
            let (name, value) = match bytes.iter().position(|&b| b == b'=') {
                Some(eq) => (&bytes[..eq], Some(&bytes[eq + 1..])),
                None => (bytes, None),
            };
            let name = OsStr::from_bytes(name);
            match (find(options, name)?, value) {
                (Target::Flag(flag), None) => **flag = true,
                (Target::Flag(_), Some(_)) => {
                    return Err(Error::option(name, "Option takes no value"));
                }
                (Target::Value(slot), Some(v)) => **slot = Some(OsStr::from_bytes(v).into()),
                (Target::Value(slot), None) => **slot = Some(next_value(name)?),
            }
        } else {
            for (i, &c) in bytes.iter().enumerate().skip(1) {
                let short = [b'-', c];
                let name = OsStr::from_bytes(&short);
                match find(options, name)? {
                    Target::Flag(flag) => **flag = true,
                    Target::Value(slot) => {
                        let attached = &bytes[i + 1..];
                        **slot = Some(if attached.is_empty() {
                            next_value(name)?
                        } else {
                            OsStr::from_bytes(attached).into()
                        });
                        break;
                    }
                }
            }
        }
    }
    Ok(rest)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(args: &[&str]) -> Option<(bool, Option<String>, Vec<String>)> {
        let args: Vec<OsString> = args.iter().map(OsString::from).collect();
        let (mut all, mut key) = (false, None);
        let rest = parse(
            &mut [
                (&["-a", "--all"], Target::Flag(&mut all)),
                (&["-k", "--key-name"], Target::Value(&mut key)),
            ],
            &args,
        )
        .ok()?;
        let rest = rest.iter().map(|s| s.to_str().unwrap().into()).collect();
        Some((all, key.map(|k| k.into_string().unwrap()), rest))
    }

    #[test]
    fn spellings() {
        for args in [
            &["-a", "-k", "x", "f"][..],
            &["-akx", "f"],
            &["-ak", "x", "f"],
            &["--all", "--key-name=x", "f"],
            &["--key-name", "x", "--all", "--", "f"],
        ] {
            assert_eq!(run(args), Some((true, Some("x".into()), vec!["f".into()])));
        }
        assert_eq!(run(&["-", "-a"]).unwrap().2, ["-", "-a"]);
        for bad in [
            &["-z"][..],
            &["--all=1"],
            &["-k"],
            &["--key-name"],
            &["--no"],
        ] {
            assert_eq!(run(bad), None, "{bad:?}");
        }
    }
}
