// SPDX-License-Identifier: GPL-3.0-or-later
//! Checks both directions of compatibility against the original C++ git-crypt.
//!
//! Needs `git-crypt` on `$PATH`, or its path in `GIT_CRYPT_ORIGINAL`. Set
//! `MOR_SKIP_INTEROP=1` to skip these tests where it is not available.

use std::ffi::OsStr;
use std::fs;
use std::io::Write;
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

const OURS: &str = env!("CARGO_BIN_EXE_mor-git-crypt");
const ALICE: &str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
const BOB: &str = "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB";

/// Runs `test(ours, theirs)` and `test(theirs, ours)`.
fn both_ways(test: impl Fn(&str, &str)) {
    if std::env::var_os("MOR_SKIP_INTEROP").is_some() {
        eprintln!("skipped: MOR_SKIP_INTEROP is set");
        return;
    }
    let original = std::env::var("GIT_CRYPT_ORIGINAL").unwrap_or_else(|_| {
        let path = std::env::var_os("PATH").unwrap_or_default();
        std::env::split_paths(&path)
            .map(|dir| dir.join("git-crypt"))
            .find(|file| file.is_file())
            .expect("the original git-crypt is needed; see the top of this file")
            .into_os_string()
            .into_string()
            .unwrap()
    });
    test(OURS, &original);
    test(&original, OURS);
}

/// A scratch directory holding a git repository, cut off from user settings.
struct Sandbox {
    dir: PathBuf,
}

impl Drop for Sandbox {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.dir);
    }
}

impl Sandbox {
    fn new() -> Self {
        static NEXT: AtomicU32 = AtomicU32::new(0);
        let id = NEXT.fetch_add(1, Ordering::Relaxed);
        let dir = Path::new(env!("CARGO_TARGET_TMPDIR"))
            .join(format!("interop {}-{id}", std::process::id()));
        fs::create_dir_all(dir.join("repo")).unwrap();
        let sandbox = Sandbox { dir };
        sandbox.git(&["init", "-q"]);
        sandbox
    }

    fn command(&self, program: impl AsRef<OsStr>) -> Command {
        let mut command = Command::new(program);
        command.current_dir(self.dir.join("repo"));
        for (name, _) in std::env::vars_os() {
            if name.to_string_lossy().starts_with("GIT_") {
                command.env_remove(name);
            }
        }
        command
            .env("HOME", &self.dir)
            .env("GNUPGHOME", self.dir.join("gnupg"))
            .env("GIT_CONFIG_GLOBAL", "/dev/null")
            .env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_AUTHOR_NAME", "Test")
            .env("GIT_AUTHOR_EMAIL", "test@example.com")
            .env("GIT_COMMITTER_NAME", "Test")
            .env("GIT_COMMITTER_EMAIL", "test@example.com");
        command
    }

    fn try_run(&self, program: &str, args: &[&str], input: &[u8]) -> Output {
        run_with_input(self.command(program).args(args), input)
    }

    fn run(&self, program: &str, args: &[&str]) -> Vec<u8> {
        self.pipe(program, args, b"")
    }

    fn pipe(&self, program: &str, args: &[&str], input: &[u8]) -> Vec<u8> {
        let output = self.try_run(program, args, input);
        assert!(output.status.success(), "{program} {args:?}: {output:?}");
        output.stdout
    }

    fn git(&self, args: &[&str]) -> Vec<u8> {
        self.run("git", args)
    }

    fn path(&self, name: &str) -> String {
        self.dir.join(name).to_str().unwrap().to_owned()
    }

    fn write(&self, name: &str, data: &[u8]) {
        let path = self.dir.join("repo").join(name);
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(path, data).unwrap();
    }

    fn read(&self, name: &str) -> Vec<u8> {
        fs::read(self.dir.join("repo").join(name)).unwrap()
    }

    fn commit(&self) {
        self.git(&["add", "-A"]);
        self.git(&["commit", "-q", "-m", "test"]);
    }

    fn blob(&self, name: &str) -> Vec<u8> {
        self.git(&["cat-file", "blob", &format!("HEAD:{name}")])
    }

    fn config(&self, name: &str) -> String {
        String::from_utf8(self.git(&["config", name])).unwrap()
    }
}

fn run_with_input(command: &mut Command, input: &[u8]) -> Output {
    let mut child = command
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut stdin = child.stdin.take().unwrap();
    thread::scope(|scope| {
        scope.spawn(move || {
            let _ = stdin.write_all(input);
        });
        child.wait_with_output().unwrap()
    })
}

/// Repeatable filler that neither git nor the cipher can treat specially.
fn noise(len: usize) -> Vec<u8> {
    let mut x = 0x9e37_79b9_7f4a_7c15u64;
    (0..len)
        .map(|_| {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 32) as u8
        })
        .collect()
}

fn is_encrypted(data: &[u8]) -> bool {
    data.starts_with(b"\0GITCRYPT\0")
}

fn mode(path: &str) -> u32 {
    fs::metadata(path).unwrap().permissions().mode() & 0o777
}

const ATTRIBUTES: &[u8] = b"secret* filter=git-crypt diff=git-crypt\n\
    *.team filter=git-crypt-team diff=git-crypt-team\n";

#[test]
fn blobs_are_identical() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        let key = s.path("key");
        s.run(a, &["keygen", &key]);
        assert_eq!(mode(&key), 0o600);
        let key_arg = format!("--key-file={key}");
        // Around the block size, the original's 1 KiB buffer, and the 8 MiB
        // point where the original starts to spill to a temporary file.
        let mib8 = 8 << 20;
        for len in [
            0,
            1,
            11,
            12,
            15,
            16,
            17,
            1023,
            1024,
            1025,
            65_537,
            mib8,
            mib8 + 1,
            20_000_003,
        ] {
            let plain = noise(len);
            let sealed = s.pipe(a, &["clean", &key_arg], &plain);
            assert_eq!(sealed.len(), len + 22);
            assert!(sealed == s.pipe(b, &["clean", &key_arg], &plain), "{len}");
            assert!(plain == s.pipe(b, &["smudge", &key_arg], &sealed), "{len}");
            s.write("sealed", &sealed);
            assert!(plain == s.run(b, &["diff", &key_arg, "sealed"]), "{len}");
        }
    });
}

#[test]
fn repository_moves_between_tools() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        let big = noise(10_000_000);
        let odd = "sub/secret [x] *é\t\"q\".txt";
        s.run(a, &["init"]);
        s.write(".gitattributes", ATTRIBUTES);
        s.write("secret.txt", b"attack at dawn\n");
        s.write("secret.empty", b"");
        s.write("secret.big", &big);
        s.write(odd, b"odd name\n");
        s.write("public.txt", b"hello\n");
        std::os::unix::fs::symlink("public.txt", s.dir.join("repo/secret.link")).unwrap();
        s.commit();
        assert!(is_encrypted(&s.blob("secret.txt")));
        assert!(!is_encrypted(&s.blob("public.txt")));

        // Same key installed by hand over, from either side.
        let key = s.path("key");
        let key2 = s.path("key2");
        s.run(a, &["export-key", &key]);
        s.run(b, &["export-key", &key2]);
        assert_eq!(fs::read(&key).unwrap(), fs::read(&key2).unwrap());
        assert_eq!(fs::read(&key).unwrap(), s.run(b, &["export-key", "-"]));
        assert_eq!(mode(&key), 0o600);
        assert_eq!(mode(&key2), 0o600);
        let installed = s.path("repo/.git/git-crypt/keys/default");
        assert_eq!(mode(&installed), 0o600);

        for (locker, unlocker) in [(b, a), (a, b), (b, b)] {
            s.run(locker, &["lock"]);
            assert!(!Path::new(&installed).exists());
            for name in ["secret.txt", "secret.big", odd] {
                assert!(is_encrypted(&s.read(name)), "{name}");
            }
            assert_eq!(s.read("public.txt"), b"hello\n");
            let config = s.git(&["config", "--list"]);
            assert!(!String::from_utf8(config).unwrap().contains("git-crypt"));

            s.run(unlocker, &["unlock", &key]);
            assert_eq!(s.read("secret.txt"), b"attack at dawn\n");
            assert_eq!(s.read("secret.empty"), b"");
            assert!(s.read("secret.big") == big);
            assert_eq!(s.read(odd), b"odd name\n");
            assert_eq!(
                s.config("filter.git-crypt.clean"),
                format!("\"{unlocker}\" clean\n")
            );
            assert_eq!(
                s.config("diff.git-crypt.textconv"),
                format!("\"{unlocker}\" diff\n")
            );
            assert_eq!(s.git(&["status", "--porcelain"]), b"");
        }

        // git diff goes through textconv.
        s.write("secret.txt", b"attack at noon\n");
        let diff = String::from_utf8(s.git(&["diff"])).unwrap();
        assert!(diff.contains("-attack at dawn\n+attack at noon"), "{diff}");

        // Neither tool overwrites uncommitted work unless forced.
        assert_eq!(s.try_run(b, &["lock"], b"").status.code(), Some(1));
        assert_eq!(s.read("secret.txt"), b"attack at noon\n");
        s.run(b, &["lock", "--force"]);
        assert!(is_encrypted(&s.read("secret.txt")));
        assert_eq!(s.try_run(b, &["lock"], b"").status.code(), Some(1));
    });
}

#[test]
fn works_from_a_subdirectory() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        s.run(a, &["init"]);
        s.write(".gitattributes", ATTRIBUTES);
        s.write("secret.txt", b"top");
        s.write("deep/er/secret.txt", b"below");
        s.commit();
        let key = s.path("key");
        s.run(a, &["export-key", &key]);
        let below = |tool: &str, args: &[&str]| {
            let mut command = s.command(tool);
            command.current_dir(s.dir.join("repo/deep/er")).args(args);
            let output = run_with_input(&mut command, b"");
            assert!(output.status.success(), "{output:?}");
            output.stdout
        };
        assert_eq!(below(a, &["status"]), below(b, &["status"]));
        below(b, &["lock"]);
        assert!(is_encrypted(&s.read("secret.txt")));
        assert!(is_encrypted(&s.read("deep/er/secret.txt")));
        below(b, &["unlock", &key]);
        assert_eq!(s.read("secret.txt"), b"top");
        assert_eq!(s.read("deep/er/secret.txt"), b"below");
    });
}

#[test]
fn named_keys() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        s.run(a, &["init"]);
        s.run(a, &["init", "-k", "team"]);
        s.write(".gitattributes", ATTRIBUTES);
        s.write("secret.txt", b"default key");
        s.write("plan.team", b"team key");
        s.commit();
        let (key, team) = (s.path("key"), s.path("team"));
        s.run(b, &["export-key", &key]);
        s.run(b, &["export-key", "--key-name=team", &team]);

        s.run(b, &["lock", "-k", "team"]);
        assert!(is_encrypted(&s.read("plan.team")));
        assert_eq!(s.read("secret.txt"), b"default key");
        s.run(b, &["unlock", &team]);
        assert_eq!(s.read("plan.team"), b"team key");
        assert_eq!(
            s.config("filter.git-crypt-team.smudge"),
            format!("\"{b}\" smudge --key-name=team\n")
        );

        s.run(b, &["lock", "--all"]);
        assert!(is_encrypted(&s.read("plan.team")));
        assert!(is_encrypted(&s.read("secret.txt")));
        s.run(b, &["unlock", &key, &team]);
        assert_eq!(s.read("plan.team"), b"team key");
        assert_eq!(s.read("secret.txt"), b"default key");

        for bad in ["default", "a/b", ""] {
            let output = s.try_run(b, &["init", "-k", bad], b"");
            assert_eq!(output.status.code(), Some(1), "{bad}");
        }
    });
}

#[test]
fn rejects_wrong_keys_and_tampering() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        let (key, wrong) = (s.path("key"), s.path("wrong"));
        s.run(a, &["keygen", &key]);
        s.run(a, &["keygen", &wrong]);
        let key_arg = format!("--key-file={key}");
        let sealed = s.pipe(a, &["clean", &key_arg], &noise(5000));
        let fails = |key: &str, data: &[u8]| {
            let output = s.try_run(b, &["smudge", &format!("--key-file={key}")], data);
            assert_eq!(output.status.code(), Some(1));
            let message = String::from_utf8(output.stderr).unwrap();
            assert!(message.contains("tampered"), "{message}");
        };
        fails(&wrong, &sealed);
        // A flipped bit in the nonce, the first byte and the last byte.
        for at in [10, 21, 22, sealed.len() - 1] {
            let mut bad = sealed.clone();
            bad[at] ^= 1;
            fails(&key, &bad);
        }
        fails(&key, &sealed[..sealed.len() - 1]);
        fails(&key, &[&sealed[..], b"x"].concat());

        // Unencrypted input passes through, with a warning.
        for plain in [&b""[..], b"short", &noise(5000)] {
            let output = s.try_run(b, &["smudge", &key_arg], plain);
            assert!(output.status.success());
            assert_eq!(output.stdout, plain);
            assert!(!output.stderr.is_empty());
        }

        // In a repository, a wrong key must not produce garbage files.
        s.run(a, &["init"]);
        s.write(".gitattributes", ATTRIBUTES);
        s.write("secret.txt", b"attack at dawn\n");
        s.commit();
        s.run(a, &["lock"]);
        let locked = s.read("secret.txt");
        assert_eq!(
            s.try_run(b, &["unlock", &wrong], b"").status.code(),
            Some(1)
        );
        // git removes the file it could not write; the commit is untouched.
        assert!(!s.dir.join("repo/secret.txt").exists());
        assert_eq!(s.blob("secret.txt"), locked);

        fs::write(&wrong, b"not a key").unwrap();
        assert_eq!(
            s.try_run(b, &["unlock", &wrong], b"").status.code(),
            Some(1)
        );
    });
}

#[test]
fn legacy_keys() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        let (legacy, new_a, new_b) = (s.path("legacy"), s.path("a"), s.path("b"));
        fs::write(&legacy, noise(96)).unwrap();
        s.run(a, &["migrate-key", &legacy, &new_a]);
        s.run(b, &["migrate-key", &legacy, &new_b]);
        assert_eq!(fs::read(&new_a).unwrap(), fs::read(&new_b).unwrap());
        assert_eq!(mode(&new_a), 0o600);

        let sealed = s.pipe(a, &["clean", &legacy], b"old");
        assert_eq!(s.pipe(b, &["smudge", &legacy], &sealed), b"old");
        let key_arg = format!("--key-file={new_b}");
        assert_eq!(s.pipe(b, &["smudge", &key_arg], &sealed), b"old");

        for len in [0, 95, 97] {
            fs::write(&legacy, noise(len)).unwrap();
            let output = s.try_run(b, &["migrate-key", &legacy, "-"], b"");
            assert_eq!(output.status.code(), Some(1), "{len}");
        }
    });
}

#[test]
fn status_reports_and_fixes() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        s.write("secret.txt", b"committed too early\n");
        s.write("public.txt", b"hello\n");
        s.commit();
        s.write(
            ".gitattributes",
            b"secret* filter=git-crypt diff=git-crypt\nnodiff filter=git-crypt\n",
        );
        s.run(a, &["init"]);
        s.write("nodiff", b"x");
        s.write("secret.untracked", b"x");
        s.git(&["add", "nodiff"]);

        for args in [
            &["status"][..],
            &["status", "-e"],
            &["status", "-u"],
            &["status", "public.txt"],
        ] {
            let (x, y) = (s.try_run(a, args, b""), s.try_run(b, args, b""));
            assert_eq!(x.status.code(), y.status.code(), "{args:?}");
            let text = |o: Output| {
                String::from_utf8(o.stdout)
                    .unwrap()
                    .replace("mor-git-crypt", "git-crypt")
            };
            let x = text(x);
            assert_eq!(x, text(y), "{args:?}");
            if args.len() == 1 {
                assert!(x.contains("NOT ENCRYPTED"), "{x}");
                assert!(x.contains("attribute not set"), "{x}");
            }
        }

        let output = String::from_utf8(s.run(b, &["status", "-f"])).unwrap();
        assert!(output.contains("secret.txt: staged encrypted version"));
        assert!(output.contains("Staged 1 encrypted file."));
        assert!(is_encrypted(&s.git(&["cat-file", "blob", ":secret.txt"])));
        assert_eq!(
            s.try_run(b, &["status", "-e", "-u"], b"").status.code(),
            Some(2)
        );
    });
}

/// Uses a stub in place of gpg, so this covers our use of gpg and the
/// `.git-crypt` layout but not GnuPG itself.
#[test]
fn gpg_users() {
    both_ways(|a, b| {
        let s = Sandbox::new();
        let stub = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fake-gpg.sh");
        s.git(&["config", "gpg.program", stub]);
        s.run(a, &["init"]);
        s.run(a, &["init", "-k", "team"]);
        s.write(".gitattributes", ATTRIBUTES);
        s.write("secret.txt", b"default key");
        s.write("plan.team", b"team key");
        s.commit();

        s.run(a, &["add-gpg-user", "alice@example.com"]);
        s.run(b, &["add-gpg-user", "--trusted", "bob"]);
        s.run(b, &["add-gpg-user", "-k", "team", &format!("0x{ALICE}")]);
        for path in [
            format!("default/0/{ALICE}"),
            format!("default/0/{BOB}"),
            format!("team/0/{ALICE}"),
        ] {
            assert!(!s.blob(&format!(".git-crypt/keys/{path}.gpg")).is_empty());
        }
        let log = String::from_utf8(s.git(&["log", "--format=%B"])).unwrap();
        assert!(log.contains(&format!(
            "Add 1 git-crypt collaborator\n\nNew collaborators:\n\n    {BOB}\n        bob <bob@example.com>\n"
        )));

        let unlock = |tool: &str, secret: &str| {
            let mut command = s.command(tool);
            command.arg("unlock").env("FAKE_GPG_SECRET", secret);
            run_with_input(&mut command, b"").status.code()
        };
        for tool in [a, b] {
            s.run(b, &["lock", "--all"]);
            assert_eq!(unlock(tool, ""), Some(1));
            assert!(is_encrypted(&s.read("secret.txt")));
            // Bob only has the default key.
            assert_eq!(unlock(tool, BOB), Some(0));
            assert_eq!(s.read("secret.txt"), b"default key");
            assert!(is_encrypted(&s.read("plan.team")));
            assert_eq!(unlock(tool, ALICE), Some(0));
            assert_eq!(s.read("plan.team"), b"team key");
        }

        for (user, reason) in [("nobody", "not found"), ("example.com", "more than one")] {
            let output = s.try_run(b, &["add-gpg-user", user], b"");
            assert_eq!(output.status.code(), Some(1));
            assert!(String::from_utf8(output.stderr).unwrap().contains(reason));
        }
    });
}

/// Both tools must write the same state directory.
#[test]
fn state_directory_is_identical() {
    both_ways(|a, b| {
        let state = |tool: &str| {
            let s = Sandbox::new();
            let stub = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fake-gpg.sh");
            s.git(&["config", "gpg.program", stub]);
            s.git(&["config", "git-crypt.repoStateDir", "etc/crypt"]);
            let key = s.path("key");
            fs::write(s.path("legacy"), noise(96)).unwrap();
            s.run(OURS, &["migrate-key", &s.path("legacy"), &key]);
            s.write("file", b"x");
            s.commit();
            s.run(tool, &["unlock", &key]);
            s.run(tool, &["add-gpg-user", "alice"]);
            (
                s.git(&["ls-tree", "-r", "HEAD"]),
                s.git(&["log", "--format=%B"]),
            )
        };
        assert_eq!(state(a), state(b));
    });
}
