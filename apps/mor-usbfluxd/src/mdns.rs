// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Discovery of `_remote-mobdev._tcp` services through the system's DNS-SD API.

use crate::server::Notifier;

#[cfg(not(target_os = "macos"))]
pub fn start(_: Notifier) {
    crate::log!(
        WARNING,
        "mDNS discovery is only available on macOS; add remotes manually"
    );
}

#[cfg(target_os = "macos")]
pub fn start(notifier: Notifier) {
    let spawned = std::thread::Builder::new()
        .name("mdns".into())
        .spawn(move || {
            loop {
                if let Err(e) = macos::browse(&notifier) {
                    crate::log!(ERROR, "mDNS browsing failed: {e}; retrying");
                } else {
                    return; // the server is gone
                }
                std::thread::sleep(std::time::Duration::from_secs(5));
            }
        });
    if let Err(e) = spawned {
        crate::log!(ERROR, "could not start mDNS discovery: {e}");
    }
}

#[cfg(target_os = "macos")]
mod macos {
    use crate::server::{Event, Notifier};
    use std::ffi::{CStr, CString, c_char, c_void};
    use std::ptr;

    const SERVICE_TYPE: &CStr = c"_remote-mobdev._tcp";
    const FLAG_ADD: u32 = 0x2;
    const RESOLVE_TIMEOUT_MS: i32 = 2000;
    /// Changes handled per batch; anything beyond this in one batch is dropped.
    const MAX_PENDING: usize = 256;

    type Ref = *mut c_void;
    type BrowseCallback =
        extern "C" fn(Ref, u32, u32, i32, *const c_char, *const c_char, *const c_char, *mut c_void);
    type ResolveCallback = extern "C" fn(
        Ref,
        u32,
        u32,
        i32,
        *const c_char,
        *const c_char,
        u16,
        u16,
        *const u8,
        *mut c_void,
    );

    // From <dns_sd.h>, implemented in libSystem.
    unsafe extern "C" {
        fn DNSServiceBrowse(
            sd: *mut Ref,
            flags: u32,
            interface: u32,
            regtype: *const c_char,
            domain: *const c_char,
            callback: BrowseCallback,
            context: *mut c_void,
        ) -> i32;
        fn DNSServiceResolve(
            sd: *mut Ref,
            flags: u32,
            interface: u32,
            name: *const c_char,
            regtype: *const c_char,
            domain: *const c_char,
            callback: ResolveCallback,
            context: *mut c_void,
        ) -> i32;
        fn DNSServiceRefSockFD(sd: Ref) -> i32;
        fn DNSServiceProcessResult(sd: Ref) -> i32;
        fn DNSServiceRefDeallocate(sd: Ref);
    }

    struct Service(Ref);

    impl Service {
        /// Waits for and dispatches one batch of callbacks. False on timeout.
        fn process(&self, timeout_ms: i32) -> Result<bool, String> {
            // SAFETY: self.0 is a live DNSServiceRef; the pollfd is valid.
            unsafe {
                let mut fd = libc::pollfd {
                    fd: DNSServiceRefSockFD(self.0),
                    events: libc::POLLIN,
                    revents: 0,
                };
                match libc::poll(&mut fd, 1, timeout_ms) {
                    0 => return Ok(false),
                    -1 => {
                        let e = std::io::Error::last_os_error();
                        if e.kind() == std::io::ErrorKind::Interrupted {
                            return Ok(true);
                        }
                        return Err(e.to_string());
                    }
                    _ => {}
                }
                check(DNSServiceProcessResult(self.0)).map(|()| true)
            }
        }
    }

    impl Drop for Service {
        fn drop(&mut self) {
            // SAFETY: the ref was initialized by a successful DNS-SD call.
            unsafe { DNSServiceRefDeallocate(self.0) };
        }
    }

    fn check(code: i32) -> Result<(), String> {
        if code == 0 {
            Ok(())
        } else {
            Err(format!("DNS-SD error {code}"))
        }
    }

    struct Change {
        added: bool,
        interface: u32,
        name: CString,
        domain: CString,
    }

    extern "C" fn on_browse(
        _: Ref,
        flags: u32,
        interface: u32,
        error: i32,
        name: *const c_char,
        _: *const c_char,
        domain: *const c_char,
        context: *mut c_void,
    ) {
        if error != 0 {
            return;
        }
        // SAFETY: context is the Vec passed to DNSServiceBrowse, only touched
        // on this thread; the strings are valid for the duration of the call.
        unsafe {
            let changes = &mut *context.cast::<Vec<Change>>();
            if changes.len() < MAX_PENDING {
                changes.push(Change {
                    added: flags & FLAG_ADD != 0,
                    interface,
                    name: CStr::from_ptr(name).to_owned(),
                    domain: CStr::from_ptr(domain).to_owned(),
                });
            }
        }
    }

    extern "C" fn on_resolve(
        _: Ref,
        _: u32,
        _: u32,
        error: i32,
        _: *const c_char,
        host: *const c_char,
        port: u16,
        _: u16,
        _: *const u8,
        context: *mut c_void,
    ) {
        if error != 0 {
            return;
        }
        // SAFETY: as in on_browse, with the Option passed to DNSServiceResolve.
        unsafe {
            *context.cast::<Option<(CString, u16)>>() =
                Some((CStr::from_ptr(host).to_owned(), u16::from_be(port)));
        }
    }

    fn resolve(change: &Change) -> Result<Option<(CString, u16)>, String> {
        let mut found: Option<(CString, u16)> = None;
        let context: *mut Option<(CString, u16)> = &mut found;
        let mut sd = ptr::null_mut();
        // SAFETY: all strings are valid; `found` outlives the service ref.
        check(unsafe {
            DNSServiceResolve(
                &mut sd,
                0,
                change.interface,
                change.name.as_ptr(),
                SERVICE_TYPE.as_ptr(),
                change.domain.as_ptr(),
                on_resolve,
                context.cast(),
            )
        })?;
        let service = Service(sd);
        service.process(RESOLVE_TIMEOUT_MS)?;
        drop(service);
        Ok(found)
    }

    /// Reports services until browsing fails or the server goes away.
    pub fn browse(notifier: &Notifier) -> Result<(), String> {
        let mut changes: Vec<Change> = Vec::new();
        let context: *mut Vec<Change> = &mut changes;
        let mut sd = ptr::null_mut();
        // SAFETY: `changes` outlives the service ref, which is dropped first,
        // and is only accessed through `context` while the ref is alive.
        check(unsafe {
            DNSServiceBrowse(
                &mut sd,
                0,
                0,
                SERVICE_TYPE.as_ptr(),
                c"local".as_ptr(),
                on_browse,
                context.cast(),
            )
        })?;
        let service = Service(sd);
        loop {
            service.process(-1)?;
            // SAFETY: callbacks only run inside process().
            let batch = unsafe { std::mem::take(&mut *context) };
            for change in batch {
                let name = change.name.to_string_lossy().into_owned();
                let event = if !change.added {
                    Event::ServiceLost { name }
                } else {
                    match resolve(&change) {
                        Ok(Some((host, port))) if port != 0 => {
                            let host = host.to_string_lossy();
                            let host = host.trim_end_matches('.').to_owned();
                            Event::ServiceFound { name, host, port }
                        }
                        Ok(_) => {
                            crate::log!(ERROR, "could not resolve mDNS service {name:?}");
                            continue;
                        }
                        Err(e) => {
                            crate::log!(ERROR, "could not resolve mDNS service {name:?}: {e}");
                            continue;
                        }
                    }
                };
                if !notifier.send(event) {
                    return Ok(());
                }
            }
        }
    }
}
