// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//
// Derived from usbfluxd's main.c:
// Copyright (C) 2009 Hector Martin, Nikias Bassen, Paul Sladen
// Copyright (C) 2013-2014 Martin Szulecki

use mor_usbfluxd::server::Server;
use mor_usbfluxd::socket::{self, Claim};
use mor_usbfluxd::{SYSTEM_SOCKET, address, log, mdns};
use std::ffi::OsString;
use std::fs::File;
use std::io::{self, Read, Write};
use std::os::fd::{AsRawFd, FromRawFd, IntoRawFd};
use std::os::unix::net::UnixStream;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::sync::atomic::{AtomicBool, AtomicI32, Ordering};

const USAGE: &str = "\
Usage: mor-usbfluxd [OPTIONS]
Makes the devices of local and remote usbmuxd instances available on one socket.

  -R, --replace-socket   Move the usbmuxd socket aside and listen in its place,
                         putting it back on exit. Needs root for the system
                         socket. Without this, --socket is required.
      --restore          Put back a socket left behind by a killed instance,
                         then exit.
  -s, --socket PATH      Socket to listen on [default with -R or --restore:
                         /var/run/usbmuxd]
  -l, --local PATH       Socket of the local usbmuxd [default: /var/run/usbmuxd].
                         With -R, where to move the original socket
                         [default: the --socket path with .orig appended]
  -r, --remote HOST[:PORT]
                         Connect to a remote usbmuxd [default port: 5000].
                         Can be repeated.
  -n, --no-usbmuxd       Run even if the local usbmuxd is not available
  -m, --no-mdns          Do not look for remotes with mDNS
  -f, --foreground       Do not run in the background (implies one -v)
  -v, --verbose          Log more; can be repeated
  -h, --help             Print this message
  -V, --version          Print the version
";

#[derive(Default)]
struct Options {
    replace: bool,
    restore: bool,
    socket: Option<PathBuf>,
    local: Option<PathBuf>,
    remotes: Vec<(String, u16)>,
    no_usbmuxd: bool,
    no_mdns: bool,
    foreground: bool,
    verbose: u8,
}

enum Parsed {
    Run(Options),
    Print(&'static str),
}

fn parse_args(args: impl Iterator<Item = OsString>) -> Result<Parsed, String> {
    let mut options = Options::default();
    let mut args = args;
    while let Some(arg) = args.next() {
        let arg = arg
            .into_string()
            .map_err(|a| format!("invalid argument {a:?}"))?;
        // Expand combined short flags such as -fvv.
        let flags: Vec<String> = match arg.strip_prefix('-') {
            Some(short) if short.len() > 1 && short.chars().all(|c| "RnmfvhV".contains(c)) => {
                short.chars().map(|c| format!("-{c}")).collect()
            }
            _ => vec![arg],
        };
        for flag in flags {
            let mut value = || args.next().ok_or_else(|| format!("{flag} needs a value"));
            match flag.as_str() {
                "-R" | "--replace-socket" => options.replace = true,
                "--restore" => options.restore = true,
                "-s" | "--socket" => options.socket = Some(value()?.into()),
                "-l" | "--local" => options.local = Some(value()?.into()),
                "-r" | "--remote" => {
                    let text = value()?;
                    options
                        .remotes
                        .push(address::parse(&text.to_string_lossy())?);
                }
                "-n" | "--no-usbmuxd" => options.no_usbmuxd = true,
                "-m" | "--no-mdns" => options.no_mdns = true,
                "-f" | "--foreground" => options.foreground = true,
                "-v" | "--verbose" => options.verbose = options.verbose.saturating_add(1),
                "-h" | "--help" => return Ok(Parsed::Print(USAGE)),
                "-V" | "--version" => {
                    return Ok(Parsed::Print(concat!(
                        "mor-usbfluxd ",
                        env!("CARGO_PKG_VERSION"),
                        "\n"
                    )));
                }
                _ => return Err(format!("unknown argument {flag:?}")),
            }
        }
    }
    Ok(Parsed::Run(options))
}

static STOP: AtomicBool = AtomicBool::new(false);
static WAKE_FD: AtomicI32 = AtomicI32::new(-1);

extern "C" fn on_signal(_: libc::c_int) {
    STOP.store(true, Ordering::Relaxed);
    // SAFETY: write is async-signal-safe and the descriptor is never closed.
    unsafe { libc::write(WAKE_FD.load(Ordering::Relaxed), [0u8].as_ptr().cast(), 1) };
}

fn install_signal_handlers(wake: &UnixStream) -> io::Result<()> {
    let fd = wake.try_clone()?;
    fd.set_nonblocking(true)?;
    WAKE_FD.store(fd.into_raw_fd(), Ordering::Relaxed);
    let handler = on_signal as extern "C" fn(libc::c_int);
    for signal in [
        libc::SIGINT,
        libc::SIGTERM,
        libc::SIGQUIT,
        libc::SIGHUP,
        libc::SIGUSR1,
        libc::SIGUSR2,
    ] {
        // SAFETY: the action is fully initialized and its handler only does
        // async-signal-safe work.
        unsafe {
            let mut action: libc::sigaction = std::mem::zeroed();
            action.sa_sigaction = handler as libc::sighandler_t;
            action.sa_flags = libc::SA_RESTART;
            libc::sigemptyset(&mut action.sa_mask);
            if libc::sigaction(signal, &action, std::ptr::null_mut()) != 0 {
                return Err(io::Error::last_os_error());
            }
        }
    }
    Ok(())
}

fn raise_descriptor_limit() {
    // SAFETY: the limits are read into and written from a valid struct.
    unsafe {
        let mut limit: libc::rlimit = std::mem::zeroed();
        if libc::getrlimit(libc::RLIMIT_NOFILE, &mut limit) == 0 {
            limit.rlim_cur = limit.rlim_max.min(10240);
            libc::setrlimit(libc::RLIMIT_NOFILE, &limit);
        }
    }
}

/// Detaches from the terminal. The original process exits once the returned
/// pipe reports that startup succeeded, or is closed because it failed.
fn daemonize() -> io::Result<File> {
    let mut pipe = [0; 2];
    // SAFETY: called before any thread is started, so the children may keep
    // running normal code; the descriptors are owned by exactly one File.
    unsafe {
        if libc::pipe(pipe.as_mut_ptr()) != 0 {
            return Err(io::Error::last_os_error());
        }
        let (mut reader, writer) = (File::from_raw_fd(pipe[0]), File::from_raw_fd(pipe[1]));
        match libc::fork() {
            -1 => return Err(io::Error::last_os_error()),
            0 => {}
            _ => {
                drop(writer);
                let mut status = [0];
                let started = reader.read_exact(&mut status).is_ok();
                libc::_exit(i32::from(!started));
            }
        }
        drop(reader);
        if libc::setsid() < 0 {
            return Err(io::Error::last_os_error());
        }
        match libc::fork() {
            -1 => Err(io::Error::last_os_error()),
            0 => Ok(writer),
            _ => libc::_exit(0),
        }
    }
}

/// Tells the original process that startup succeeded and drops the terminal.
fn finish_daemonizing(mut started: File) -> io::Result<()> {
    std::env::set_current_dir("/")?;
    let null = File::options().read(true).write(true).open("/dev/null")?;
    log::disable_stderr();
    started.write_all(&[1])?;
    for fd in 0..=2 {
        // SAFETY: replaces the standard descriptors with a valid one.
        if unsafe { libc::dup2(null.as_raw_fd(), fd) } < 0 {
            return Err(io::Error::last_os_error());
        }
    }
    Ok(())
}

fn absolute(path: &Path) -> Result<PathBuf, String> {
    std::path::absolute(path).map_err(|e| format!("invalid path {}: {e}", path.display()))
}

fn run(options: Options) -> Result<(), String> {
    let system = options.replace || options.restore;
    let socket = match &options.socket {
        Some(path) => absolute(path)?,
        None if system => SYSTEM_SOCKET.into(),
        None => return Err("give --socket PATH, or --replace-socket to use the system's".into()),
    };
    let local = match &options.local {
        Some(path) => absolute(path)?,
        None if system => {
            let mut path = socket.clone().into_os_string();
            path.push(".orig");
            path.into()
        }
        None => SYSTEM_SOCKET.into(),
    };
    if socket == local {
        return Err("--socket and --local must be different".into());
    }

    log::set_level(options.verbose.saturating_add(if options.foreground {
        log::INFO
    } else {
        log::NOTICE
    }));
    if options.restore {
        let text = if socket::restore(&socket, &local)? {
            "restored"
        } else {
            "nothing to restore"
        };
        println!("{}: {text}", socket.display());
        return Ok(());
    }

    let started = if options.foreground {
        None
    } else {
        let started = daemonize().map_err(|e| format!("cannot run in the background: {e}"))?;
        log::enable_syslog();
        Some(started)
    };
    raise_descriptor_limit();
    let wake = UnixStream::pair().map_err(|e| e.to_string())?;
    // From here on signals end the main loop, so the socket is always restored.
    install_signal_handlers(&wake.1).map_err(|e| format!("cannot handle signals: {e}"))?;

    // `claim` is declared before `server` so that it is dropped after it.
    let (claim, listener, local) = if options.replace {
        let (claim, listener) = Claim::replace(&socket, &local, options.no_usbmuxd)?;
        let local = claim.moved().map(Path::to_owned);
        (claim, listener, local)
    } else {
        if !options.no_usbmuxd
            && let Err(e) = UnixStream::connect(&local)
        {
            return Err(format!(
                "no usbmuxd is available at {}: {e}",
                local.display()
            ));
        }
        let (claim, listener) = Claim::listen(&socket)?;
        (claim, listener, Some(local))
    };
    let mut server = Server::new(listener, local, wake).map_err(|e| e.to_string())?;
    for (host, port) in options.remotes {
        if server.add_remote(None, host.clone(), port, None).is_err() {
            log!(ERROR, "cannot add remote {host}:{port}");
        }
    }
    if options.no_mdns {
        log!(INFO, "mDNS discovery is disabled");
    } else {
        mdns::start(server.notifier());
    }
    if let Some(started) = started {
        finish_daemonizing(started).map_err(|e| format!("cannot detach: {e}"))?;
    }
    log!(NOTICE, "listening on {}", socket.display());
    let result = server.run(&STOP).map_err(|e| format!("poll failed: {e}"));
    log!(NOTICE, "shutting down");
    drop(server);
    drop(claim);
    result
}

fn main() -> ExitCode {
    let options = match parse_args(std::env::args_os().skip(1)) {
        Ok(Parsed::Run(options)) => options,
        Ok(Parsed::Print(text)) => {
            print!("{text}");
            return ExitCode::SUCCESS;
        }
        Err(e) => {
            eprintln!("mor-usbfluxd: {e}\n\n{USAGE}");
            return ExitCode::from(2);
        }
    };
    match run(options) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            log!(FATAL, "{e}");
            ExitCode::FAILURE
        }
    }
}
