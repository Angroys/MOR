// SPDX-License-Identifier: GPL-3.0-only

//! Turns termination signals into an ordinary return value, so that the fans can be handed
//! back in normal code instead of a signal handler.

use std::io;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
use std::ptr::null_mut;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

/// Every signal that would otherwise end or suspend the process, apart from crashes and
/// SIGKILL/SIGSTOP, which cannot be caught.
const SIGNALS: [i32; 7] = [
    libc::SIGHUP,
    libc::SIGINT,
    libc::SIGQUIT,
    libc::SIGTERM,
    libc::SIGTSTP,
    libc::SIGUSR1,
    libc::SIGUSR2,
];

pub struct Stop {
    queue: OwnedFd,
    stopped: AtomicBool,
    asleep: AtomicBool,
}

impl Stop {
    /// From here on the signals above no longer end the process: call [`Self::wait`].
    pub fn install() -> io::Result<Self> {
        // SAFETY: kqueue returns -1 or a new descriptor that nothing else owns.
        let queue = unsafe {
            match libc::kqueue() {
                -1 => return Err(io::Error::last_os_error()),
                fd => OwnedFd::from_raw_fd(fd),
            }
        };
        for signal in SIGNALS {
            let event = libc::kevent {
                ident: signal as usize,
                filter: libc::EVFILT_SIGNAL,
                flags: libc::EV_ADD | libc::EV_CLEAR,
                fflags: 0,
                data: 0,
                udata: null_mut(),
            };
            // SAFETY: one valid change is passed and no events are requested. kqueue
            // still reports signals whose action is to ignore them.
            unsafe {
                if libc::kevent(
                    queue.as_raw_fd(),
                    &event,
                    1,
                    null_mut(),
                    0,
                    std::ptr::null(),
                ) == -1
                {
                    return Err(io::Error::last_os_error());
                }
                libc::signal(signal, libc::SIG_IGN);
            }
        }
        Ok(Self {
            queue,
            stopped: AtomicBool::new(false),
            asleep: AtomicBool::new(false),
        })
    }

    /// Sleeps without polling. Returns true as soon as a signal has arrived.
    pub fn wait(&self, duration: Duration) -> bool {
        if self.is_stopped() {
            return true;
        }
        let timeout = libc::timespec {
            tv_sec: duration.as_secs() as libc::time_t,
            tv_nsec: duration.subsec_nanos().into(),
        };
        // SAFETY: a zeroed kevent is valid, and there is room for the one event requested.
        let count = unsafe {
            let mut event: libc::kevent = std::mem::zeroed();
            libc::kevent(
                self.queue.as_raw_fd(),
                std::ptr::null(),
                0,
                &mut event,
                1,
                &timeout,
            )
        };
        // An error would make this return at once for ever, so it stops control too.
        if count != 0 {
            self.stopped.store(true, Ordering::SeqCst);
        }
        self.is_stopped()
    }

    pub fn is_stopped(&self) -> bool {
        self.stopped.load(Ordering::SeqCst)
    }

    pub fn set_asleep(&self, asleep: bool) {
        self.asleep.store(asleep, Ordering::SeqCst);
    }

    pub fn is_asleep(&self) -> bool {
        self.asleep.load(Ordering::SeqCst)
    }
}
