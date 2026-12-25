//! Shows the site in a separate Chrome instance with its own profile, steered over a private pipe.
//! All methods run on the main thread; reading, writing and waiting happen on helper threads.

use crate::{
    app::{log, on_main},
    cdp::{Action, Cdp},
    config::Config,
};
use serde_json::Value;
use std::{
    cell::{Cell, RefCell},
    fs::{self, File},
    io::{self, BufRead, BufReader, Write},
    os::{
        fd::{AsRawFd, FromRawFd, OwnedFd},
        unix::process::CommandExt,
    },
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::mpsc::{Sender, channel},
    thread,
};

/// Position and size with the origin at the top left of the main display, as Chrome expects.
#[derive(Clone, Copy, Debug)]
pub struct Bounds {
    pub x: i64,
    pub y: i64,
    pub width: i64,
    pub height: i64,
}

struct Running {
    pid: libc::pid_t,
    cdp: Cdp,
    to_chrome: Sender<String>,
}

pub struct Chrome {
    exe: PathBuf,
    profile: PathBuf,
    kiosk: bool,
    url: String,
    script: String,
    health: String,
    /// Changes on every start and stop, so late callbacks are ignored.
    run: Cell<u64>,
    state: RefCell<Option<Running>>,
}

pub fn available(exe: &Path) -> bool {
    use std::os::unix::fs::PermissionsExt;
    fs::metadata(exe).is_ok_and(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
}

/// Chrome talks on descriptors 3 and 4. Occupying them here means neither our pipes nor the ones
/// `Command` makes internally can have those numbers when the child sets them up.
pub fn reserve_descriptors() {
    while let Ok(f) = File::open("/dev/null") {
        let fd = f.as_raw_fd();
        if fd > 4 {
            break;
        }
        std::mem::forget(f);
    }
}

fn pipe() -> io::Result<(OwnedFd, OwnedFd)> {
    let mut fds = [0; 2];
    // SAFETY: fds has room for two descriptors, which are owned from here on.
    unsafe {
        if libc::pipe(fds.as_mut_ptr()) != 0 {
            return Err(io::Error::last_os_error());
        }
        for fd in fds {
            libc::fcntl(fd, libc::F_SETFD, libc::FD_CLOEXEC);
        }
        Ok((OwnedFd::from_raw_fd(fds[0]), OwnedFd::from_raw_fd(fds[1])))
    }
}

impl Chrome {
    pub fn new(config: &Config, profile: PathBuf) -> Self {
        if let Err(e) = fs::create_dir_all(&profile) {
            log(&format!("chrome profile: {e}"));
        }
        // A copy left behind by an earlier run (only ones using this kiosk's own profile).
        let _ = Command::new("/usr/bin/pkill")
            .args(["-f", "--", &format!("--user-data-dir={}", profile.display())])
            .status();
        Self {
            exe: config.chrome.clone(),
            profile,
            kiosk: !config.preview,
            url: config.url.clone(),
            script: config.inject.clone(),
            health: config.health.clone(),
            run: Cell::new(0),
            state: RefCell::new(None),
        }
    }

    pub fn start(&self, b: Bounds) {
        if self.state.borrow().is_some() {
            return;
        }
        self.run.set(self.run.get() + 1);
        match self.spawn(b) {
            Ok(running) => {
                *self.state.borrow_mut() = Some(running);
                log("chrome started");
                self.act();
            }
            Err(e) => log(&format!("chrome failed to start: {e}")),
        }
    }

    fn spawn(&self, b: Bounds) -> io::Result<Running> {
        let (child_in, our_out) = pipe()?;
        let (our_in, child_out) = pipe()?;
        let mut cmd = Command::new(&self.exe);
        cmd.arg(format!("--user-data-dir={}", self.profile.display()))
            .arg("--remote-debugging-pipe")
            .args(self.kiosk.then_some("--kiosk"))
            .arg(format!("--window-position={},{}", b.x, b.y))
            .arg(format!("--window-size={},{}", b.width, b.height))
            .args([
                "--no-first-run",
                "--no-default-browser-check",
                "--use-mock-keychain",
                "--noerrdialogs",
                "--disable-session-crashed-bubble",
                "--hide-crash-restore-bubble",
                "--disable-features=Translate",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "--disable-backgrounding-occluded-windows",
                "about:blank",
            ])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        let (fd_in, fd_out) = (child_in.as_raw_fd(), child_out.as_raw_fd());
        // SAFETY: only async-signal-safe calls between fork and exec. Descriptors 3 and 4 are
        // free to overwrite in the child, see reserve_descriptors.
        unsafe {
            cmd.pre_exec(move || {
                let mut none = std::mem::zeroed();
                libc::sigemptyset(&mut none);
                libc::pthread_sigmask(libc::SIG_SETMASK, &none, std::ptr::null_mut());
                if libc::dup2(fd_in, 3) < 0 || libc::dup2(fd_out, 4) < 0 {
                    return Err(io::Error::last_os_error());
                }
                Ok(())
            });
        }
        let mut child = cmd.spawn()?;
        let pid = child.id() as libc::pid_t;
        let me = self.run.get();

        let (to_chrome, messages) = channel::<String>();
        let mut writer = File::from(our_out);
        thread::spawn(move || {
            for m in messages {
                if writer.write_all(m.as_bytes()).and_then(|()| writer.write_all(&[0])).is_err() {
                    break;
                }
            }
        });
        thread::spawn(move || {
            let mut reader = BufReader::new(File::from(our_in));
            let mut buf = Vec::new();
            while reader.read_until(0, &mut buf).is_ok_and(|n| n > 0) {
                if buf.last() == Some(&0) {
                    buf.pop();
                }
                if let Ok(msg) = serde_json::from_slice::<Value>(&buf) {
                    on_main(move |app| app.with_chrome(|c| c.receive(me, &msg)));
                }
                buf.clear();
            }
        });
        thread::spawn(move || {
            let _ = child.wait();
            on_main(move |app| app.chrome_exited(me));
        });
        Ok(Running { pid, cdp: Cdp::new(&self.url, &self.script, &self.health), to_chrome })
    }

    /// Forgets the process; true if it was the current one rather than one already stopped.
    pub fn exited(&self, run: u64) -> bool {
        self.run.get() == run && self.state.borrow_mut().take().is_some()
    }

    pub fn stop(&self) {
        self.run.set(self.run.get() + 1);
        if let Some(r) = self.state.borrow_mut().take() {
            terminate(r.pid);
        }
    }

    pub fn reload(&self) {
        self.update(Cdp::reload);
    }

    pub fn check(&self) {
        self.update(Cdp::check);
    }

    fn receive(&self, run: u64, msg: &Value) {
        if self.run.get() == run {
            self.update(|cdp| cdp.handle(msg));
        }
    }

    fn update(&self, f: impl FnOnce(&mut Cdp)) {
        if let Some(r) = self.state.borrow_mut().as_mut() {
            f(&mut r.cdp);
        }
        self.act();
    }

    fn act(&self) {
        let mut state = self.state.borrow_mut();
        let Some(r) = state.as_mut() else { return };
        for action in r.cdp.take_actions() {
            match action {
                Action::Send(m) => drop(r.to_chrome.send(m)),
                Action::Log(m) => log(&m),
                // Its exit is noticed like any other, and it is started again.
                Action::Restart => terminate(r.pid),
            }
        }
    }
}

fn terminate(pid: libc::pid_t) {
    // SAFETY: plain system call. The pid is ours: it is forgotten as soon as its exit is seen.
    unsafe { libc::kill(pid, libc::SIGTERM) };
}
