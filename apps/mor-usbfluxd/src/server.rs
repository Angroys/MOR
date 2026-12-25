// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//
// Derived from usbfluxd's client.c, usbmux_remote.c and main.c:
// Copyright (C) 2009 Hector Martin, Nikias Bassen, Paul Sladen
// Copyright (C) 2018 Nikias Bassen
//! The event loop. One thread owns all state and polls every connection;
//! only name resolution and TCP connects run on short-lived worker threads.
//!
//! A *client* is a connection accepted on our socket. A *backend* is a
//! connection we made to a usbmuxd: one long-lived listener per instance, and
//! one per forwarded request or device connection.

use crate::proto::{self, DeviceEvent, Packet};
use crate::{address, log};
use plist::{Dictionary, Value};
use std::collections::BTreeMap;
use std::fs::File;
use std::io::{self, ErrorKind, Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::os::fd::{AsRawFd, OwnedFd, RawFd};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, SyncSender, sync_channel};
use std::time::{Duration, Instant};

const MAX_CLIENTS: usize = 1024;
const MAX_CONNECTING: usize = 64;
const MAX_DEVICES_PER_INSTANCE: usize = 128;
/// Longest attach message that is stored and passed on.
const MAX_DEVICE_MESSAGE: usize = 0x2000;
/// Unsent protocol replies after which a client that does not read is dropped.
const MAX_REPLY_BACKLOG: usize = 0x80_0000;
/// Data buffered per direction of a device connection.
const TUNNEL_BUFFER: usize = 0x4_0000;
const READ_CHUNK: usize = 0x1_0000;
const MAX_INFO_CHARS: usize = 128;

const CONNECT_TIMEOUT: Duration = Duration::from_secs(5);
const PROBE_TIMEOUT: Duration = Duration::from_secs(2);
/// Idle time after which a remote is checked for being reachable.
const PROBE_INTERVAL: Duration = Duration::from_secs(10);
const LOCAL_RETRY: Duration = Duration::from_secs(5);
/// Time to deliver remaining data after one side of a connection closed.
const DRAIN_TIMEOUT: Duration = Duration::from_secs(10);

type ClientId = u64;
type BackendId = u64;

pub enum Event {
    Connected {
        backend: BackendId,
        result: io::Result<TcpStream>,
    },
    Probed {
        backend: BackendId,
        reachable: bool,
    },
    ServiceFound {
        name: String,
        host: String,
        port: u16,
    },
    ServiceLost {
        name: String,
    },
}

/// Lets other threads send events to the server and wake it up.
#[derive(Clone)]
pub struct Notifier {
    tx: SyncSender<Event>,
    wake: Arc<UnixStream>,
}

impl Notifier {
    /// Returns false once the server is gone.
    pub fn send(&self, event: Event) -> bool {
        if self.tx.send(event).is_err() {
            return false;
        }
        // If the pipe is full the server is already due to wake up.
        let _ = (&*self.wake).write(&[0]);
        true
    }
}

/// A non-blocking stream with its unprocessed input and unsent output. The
/// stream is absent while the connection is still being made.
#[derive(Default)]
struct Conn {
    io: Option<File>,
    input: Vec<u8>,
    output: Vec<u8>,
}

impl Conn {
    fn new(fd: OwnedFd) -> Self {
        Self {
            io: Some(File::from(fd)),
            ..Self::default()
        }
    }

    fn fd(&self) -> Option<RawFd> {
        self.io.as_ref().map(AsRawFd::as_raw_fd)
    }

    /// Reads once. `Ok(None)` means nothing was available, `Ok(Some(0))` EOF.
    fn read(&mut self, buf: &mut [u8]) -> io::Result<Option<usize>> {
        let Some(io) = &mut self.io else {
            return Ok(None);
        };
        match io.read(buf) {
            Ok(n) => Ok(Some(n)),
            Err(e) if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::Interrupted) => {
                Ok(None)
            }
            Err(e) => Err(e),
        }
    }

    fn flush(&mut self) -> io::Result<()> {
        let Some(io) = &mut self.io else {
            return Ok(());
        };
        let mut sent = 0;
        let result = loop {
            if sent == self.output.len() {
                break Ok(());
            }
            match io.write(&self.output[sent..]) {
                Ok(0) => break Err(ErrorKind::WriteZero.into()),
                Ok(n) => sent += n,
                Err(e) if e.kind() == ErrorKind::Interrupted => {}
                Err(e) if e.kind() == ErrorKind::WouldBlock => break Ok(()),
                Err(e) => break Err(e),
            }
        };
        self.output.drain(..sent);
        result
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum ClientState {
    Command,
    Listening,
    /// A request was passed on; input is not read until it is answered.
    Waiting(BackendId),
    Tunnel(BackendId),
    /// Only remaining output is delivered.
    Closing,
}

#[derive(Default)]
struct ClientInfo {
    bundle_id: Option<String>,
    prog_name: Option<String>,
    library_version: u32,
}

struct Client {
    conn: Conn,
    state: ClientState,
    /// 0 for binary messages, 1 for plists.
    proto: u32,
    info: ClientInfo,
    deadline: Option<Instant>,
}

struct Endpoint {
    /// The mDNS service name; `None` if the remote was added by address.
    service: Option<String>,
    host: String,
    port: u16,
}

struct Listener {
    /// `None` for the local usbmuxd.
    endpoint: Option<Endpoint>,
    /// Whether the instance accepted our listen request.
    listening: bool,
    /// The client that asked to add this instance, until it is connected.
    requester: Option<(ClientId, u32)>,
    last_active: Instant,
    probing: bool,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Request {
    Connect,
    Forward,
}

enum Role {
    Listener(Listener),
    Request {
        client: ClientId,
        tag: u32,
        kind: Request,
    },
    Tunnel {
        client: ClientId,
        eof: bool,
    },
}

struct Backend {
    conn: Conn,
    remote: u8,
    role: Role,
}

#[derive(Clone, Copy)]
enum Token {
    Accept,
    Wake,
    Client(ClientId),
    Backend(BackendId),
}

pub struct Server {
    listener: UnixListener,
    /// Socket of the local usbmuxd, if it is to be used.
    local: Option<PathBuf>,
    local_retry: Option<Instant>,
    accept_retry: Option<Instant>,
    wake: UnixStream,
    events: Receiver<Event>,
    notifier: Notifier,
    clients: BTreeMap<ClientId, Client>,
    backends: BTreeMap<BackendId, Backend>,
    /// Attach messages by mapped device ID.
    devices: BTreeMap<u32, Dictionary>,
    next_id: u64,
    scratch: Vec<u8>,
}

impl Server {
    /// `wake` is a pair whose first end is polled and drained; writing to the
    /// second end wakes the server.
    pub fn new(
        listener: UnixListener,
        local: Option<PathBuf>,
        wake: (UnixStream, UnixStream),
    ) -> io::Result<Self> {
        listener.set_nonblocking(true)?;
        wake.0.set_nonblocking(true)?;
        wake.1.set_nonblocking(true)?;
        let (tx, events) = sync_channel(256);
        let mut server = Self {
            listener,
            local,
            local_retry: None,
            accept_retry: None,
            wake: wake.0,
            events,
            notifier: Notifier {
                tx,
                wake: Arc::new(wake.1),
            },
            clients: BTreeMap::new(),
            backends: BTreeMap::new(),
            devices: BTreeMap::new(),
            next_id: 1,
            scratch: vec![0; READ_CHUNK],
        };
        server.connect_local();
        Ok(server)
    }

    pub fn notifier(&self) -> Notifier {
        self.notifier.clone()
    }

    /// Serves until `stop` is set and the wake pair is written to.
    pub fn run(&mut self, stop: &AtomicBool) -> io::Result<()> {
        while !stop.load(Ordering::Relaxed) {
            let (mut fds, tokens) = self.poll_set();
            let timeout = self.poll_timeout();
            // SAFETY: fds is a valid array of the given length.
            let n = unsafe { libc::poll(fds.as_mut_ptr(), fds.len() as libc::nfds_t, timeout) };
            if n < 0 {
                let e = io::Error::last_os_error();
                if e.kind() != ErrorKind::Interrupted {
                    return Err(e);
                }
                continue;
            }
            for (fd, token) in fds.iter().zip(tokens) {
                if fd.revents == 0 {
                    continue;
                }
                match token {
                    Token::Accept => self.accept(),
                    Token::Wake => self.handle_events(),
                    Token::Client(id) => self.client_ready(id, fd.revents),
                    Token::Backend(id) => self.backend_ready(id, fd.revents),
                }
            }
            self.tick();
        }
        Ok(())
    }

    fn poll_set(&self) -> (Vec<libc::pollfd>, Vec<Token>) {
        let capacity = 2 + self.clients.len() + self.backends.len();
        let mut fds = Vec::with_capacity(capacity);
        let mut tokens = Vec::with_capacity(capacity);
        let mut add = |fd: RawFd, read: bool, write: bool, token| {
            let mut events = 0;
            if read {
                events |= libc::POLLIN;
            }
            if write {
                events |= libc::POLLOUT;
            }
            fds.push(libc::pollfd {
                fd,
                events,
                revents: 0,
            });
            tokens.push(token);
        };
        add(self.wake.as_raw_fd(), true, false, Token::Wake);
        if self.clients.len() < MAX_CLIENTS && self.accept_retry.is_none() {
            add(self.listener.as_raw_fd(), true, false, Token::Accept);
        }
        for (id, client) in &self.clients {
            let Some(fd) = client.conn.fd() else { continue };
            let read = match client.state {
                ClientState::Command | ClientState::Listening => true,
                ClientState::Waiting(_) | ClientState::Closing => false,
                ClientState::Tunnel(b) => {
                    self.backends
                        .get(&b)
                        .is_some_and(|b| b.conn.output.len() < TUNNEL_BUFFER)
                        && client.deadline.is_none()
                }
            };
            let write = !client.conn.output.is_empty();
            // Hangups are reported even without any requested events. That is
            // wanted while waiting, but would spin for a throttled tunnel.
            if read || write || matches!(client.state, ClientState::Waiting(_)) {
                add(fd, read, write, Token::Client(*id));
            }
        }
        for (id, backend) in &self.backends {
            let Some(fd) = backend.conn.fd() else {
                continue;
            };
            let read = match backend.role {
                Role::Tunnel { client, eof } => {
                    !eof && self.clients.get(&client).is_some_and(|c| {
                        c.conn.output.len() < TUNNEL_BUFFER && c.deadline.is_none()
                    })
                }
                _ => true,
            };
            let write = !backend.conn.output.is_empty();
            if read || write {
                add(fd, read, write, Token::Backend(*id));
            }
        }
        (fds, tokens)
    }

    /// Sleeps indefinitely unless something is waiting for time to pass.
    fn poll_timeout(&self) -> i32 {
        let retry = self.accept_retry.is_some()
            || self.local_retry.is_some()
            || self.clients.values().any(|c| c.deadline.is_some());
        let probes = self
            .backends
            .values()
            .any(|b| matches!(&b.role, Role::Listener(l) if l.endpoint.is_some()));
        match (retry, probes) {
            (true, _) => 1000,
            (false, true) => 5000,
            (false, false) => -1,
        }
    }

    fn tick(&mut self) {
        let now = Instant::now();
        if self.accept_retry.is_some_and(|at| now >= at) {
            self.accept_retry = None;
        }
        if self.local_retry.is_some_and(|at| now >= at) {
            self.connect_local();
        }
        let expired: Vec<_> = self
            .clients
            .iter()
            .filter(|(_, c)| c.deadline.is_some_and(|at| now >= at))
            .map(|(id, _)| *id)
            .collect();
        for id in expired {
            self.close_client(id);
        }
        for (id, backend) in &mut self.backends {
            let Role::Listener(listener) = &mut backend.role else {
                continue;
            };
            let Some(endpoint) = &listener.endpoint else {
                continue;
            };
            if backend.conn.io.is_none()
                || listener.probing
                || now.duration_since(listener.last_active) < PROBE_INTERVAL
            {
                continue;
            }
            let (id, notifier) = (*id, self.notifier.clone());
            let (host, port) = (endpoint.host.clone(), endpoint.port);
            listener.probing = spawn("probe", move || {
                let reachable = connect_tcp(&host, port, PROBE_TIMEOUT).is_ok();
                notifier.send(Event::Probed {
                    backend: id,
                    reachable,
                });
            });
        }
    }

    fn new_id(&mut self) -> u64 {
        let id = self.next_id;
        self.next_id += 1;
        id
    }

    // ---- Events from other threads ----

    fn handle_events(&mut self) {
        let mut buf = [0; 64];
        while matches!((&self.wake).read(&mut buf), Ok(n) if n > 0) {}
        while let Ok(event) = self.events.try_recv() {
            match event {
                Event::Connected { backend, result } => self.backend_connected(backend, result),
                Event::Probed { backend, reachable } => {
                    let Some(b) = self.backends.get_mut(&backend) else {
                        continue;
                    };
                    let Role::Listener(listener) = &mut b.role else {
                        continue;
                    };
                    listener.probing = false;
                    listener.last_active = Instant::now();
                    if !reachable {
                        self.drop_backend(backend, "remote is unreachable");
                    }
                }
                Event::ServiceFound { name, host, port } => {
                    if let Err(code) = self.add_remote(Some(name.clone()), host, port, None) {
                        log!(DEBUG, "not adding mDNS service {name:?} (code {code})");
                    }
                }
                Event::ServiceLost { name } => {
                    self.remove_remote(|e| e.service.as_ref() == Some(&name));
                }
            }
        }
    }

    fn backend_connected(&mut self, id: BackendId, result: io::Result<TcpStream>) {
        // The client may have gone away in the meantime.
        let Some(backend) = self.backends.get_mut(&id) else {
            return;
        };
        match result {
            Ok(stream) => {
                backend.conn.io = Some(File::from(OwnedFd::from(stream)));
                if let Role::Listener(listener) = &mut backend.role {
                    listener.last_active = Instant::now();
                    if let Some(e) = &listener.endpoint {
                        log!(NOTICE, "added remote {:?} port {}", e.host, e.port);
                    }
                    if let Some((client, tag)) = listener.requester.take() {
                        self.finish_request(client, tag, proto::RESULT_OK);
                    }
                }
                self.flush_backend(id);
            }
            Err(e) => self.drop_backend(id, &format!("cannot connect: {e}")),
        }
    }

    // ---- Instances ----

    fn connect_local(&mut self) {
        let Some(path) = &self.local else { return };
        self.local_retry = None;
        match connect_unix(path) {
            Ok(fd) => {
                self.add_listener(0, None, Conn::new(fd), None);
            }
            Err(e) => {
                log!(DEBUG, "cannot connect to {}: {e}", path.display());
                self.local_retry = Some(Instant::now() + LOCAL_RETRY);
            }
        }
    }

    fn add_listener(
        &mut self,
        remote: u8,
        endpoint: Option<Endpoint>,
        mut conn: Conn,
        requester: Option<(ClientId, u32)>,
    ) -> BackendId {
        conn.output = proto::encode_plist(0, proto::request("Listen"));
        let id = self.new_id();
        let role = Role::Listener(Listener {
            endpoint,
            listening: false,
            requester,
            last_active: Instant::now(),
            probing: false,
        });
        self.backends.insert(id, Backend { conn, remote, role });
        id
    }

    fn endpoints(&self) -> impl Iterator<Item = (BackendId, u8, &Listener, &Endpoint)> {
        self.backends.iter().filter_map(|(id, b)| match &b.role {
            Role::Listener(l) => l.endpoint.as_ref().map(|e| (*id, b.remote, l, e)),
            _ => None,
        })
    }

    /// Starts connecting to a remote usbmuxd.
    pub fn add_remote(
        &mut self,
        service: Option<String>,
        host: String,
        port: u16,
        requester: Option<(ClientId, u32)>,
    ) -> Result<BackendId, u32> {
        if !address::valid_host(&host) || port == 0 {
            return Err(proto::RESULT_CONNREFUSED);
        }
        if self.endpoints().any(|(_, _, _, e)| {
            (service.is_some() && e.service == service) || (e.host == host && e.port == port)
        }) {
            return Err(proto::RESULT_BADDEV);
        }
        let Some(remote) =
            (1..=u8::MAX).find(|id| !self.endpoints().any(|(_, used, _, _)| used == *id))
        else {
            log!(ERROR, "too many remotes; remove one before adding more");
            return Err(proto::RESULT_CONNREFUSED);
        };
        self.check_connecting()?;
        let endpoint = Endpoint {
            service,
            host: host.clone(),
            port,
        };
        let id = self.add_listener(remote, Some(endpoint), Conn::default(), requester);
        if !self.start_connect(id, host, port) {
            self.backends.remove(&id);
            return Err(proto::RESULT_CONNREFUSED);
        }
        Ok(id)
    }

    fn remove_remote(&mut self, matches: impl Fn(&Endpoint) -> bool) -> bool {
        let found = self
            .endpoints()
            .find(|(_, _, _, e)| matches(e))
            .map(|(id, ..)| id);
        if let Some(id) = found {
            self.drop_backend(id, "removed");
        }
        found.is_some()
    }

    fn check_connecting(&self) -> Result<(), u32> {
        let connecting = self
            .backends
            .values()
            .filter(|b| b.conn.io.is_none())
            .count();
        if connecting < MAX_CONNECTING {
            Ok(())
        } else {
            log!(WARNING, "too many connections being made; refusing another");
            Err(proto::RESULT_CONNREFUSED)
        }
    }

    fn start_connect(&self, backend: BackendId, host: String, port: u16) -> bool {
        let notifier = self.notifier.clone();
        spawn("connect", move || {
            let result = connect_tcp(&host, port, CONNECT_TIMEOUT);
            notifier.send(Event::Connected { backend, result });
        })
    }

    /// Opens a connection to an instance on behalf of a client, which then
    /// waits for the answer to `message`.
    fn forward(
        &mut self,
        client: ClientId,
        tag: u32,
        remote: u8,
        kind: Request,
        message: Dictionary,
    ) -> Result<(), u32> {
        let output = proto::encode_plist(tag, message);
        let role = Role::Request { client, tag, kind };
        let id = self.new_id();
        if remote == 0 {
            let path = self.local.as_ref().ok_or(proto::RESULT_BADDEV)?;
            let fd = connect_unix(path).map_err(|e| {
                log!(ERROR, "cannot connect to {}: {e}", path.display());
                proto::RESULT_CONNREFUSED
            })?;
            let conn = Conn {
                output,
                ..Conn::new(fd)
            };
            self.backends.insert(id, Backend { conn, remote, role });
        } else {
            let (host, port) = self
                .endpoints()
                .find(|(_, r, l, _)| *r == remote && l.listening)
                .map(|(_, _, _, e)| (e.host.clone(), e.port))
                .ok_or(proto::RESULT_BADDEV)?;
            self.check_connecting()?;
            let conn = Conn {
                output,
                ..Conn::default()
            };
            self.backends.insert(id, Backend { conn, remote, role });
            if !self.start_connect(id, host, port) {
                self.backends.remove(&id);
                return Err(proto::RESULT_CONNREFUSED);
            }
        }
        if let Some(c) = self.clients.get_mut(&client) {
            c.state = ClientState::Waiting(id);
        }
        Ok(())
    }

    // ---- Backends ----

    fn backend_ready(&mut self, id: BackendId, revents: i16) {
        if revents & libc::POLLOUT != 0 {
            self.flush_backend(id);
        }
        if revents & !libc::POLLOUT == 0 {
            return;
        }
        let Some(backend) = self.backends.get_mut(&id) else {
            return;
        };
        let read = backend.conn.read(&mut self.scratch);
        let hangup = revents & (libc::POLLHUP | libc::POLLERR | libc::POLLNVAL) != 0;
        let n = match read {
            Ok(None) if !hangup => return,
            Ok(Some(n)) if n > 0 => n,
            Ok(_) => return self.drop_backend(id, "connection closed"),
            Err(e) => return self.drop_backend(id, &format!("read failed: {e}")),
        };
        match &mut backend.role {
            Role::Tunnel { client, .. } => {
                let client = *client;
                if let Some(c) = self.clients.get_mut(&client) {
                    c.conn.output.extend_from_slice(&self.scratch[..n]);
                    self.flush_client(client);
                }
            }
            role => {
                if let Role::Listener(listener) = role {
                    listener.last_active = Instant::now();
                }
                backend.conn.input.extend_from_slice(&self.scratch[..n]);
                self.process_backend(id);
            }
        }
    }

    fn process_backend(&mut self, id: BackendId) {
        while let Some(backend) = self.backends.get_mut(&id) {
            if matches!(backend.role, Role::Tunnel { .. }) {
                return;
            }
            let packet = match proto::take_packet(&mut backend.conn.input, proto::MAX_MUX_MESSAGE) {
                Ok(Some(packet)) => packet,
                Ok(None) => return,
                Err(e) => return self.drop_backend(id, &e.to_string()),
            };
            if packet.version > 1 {
                return self.drop_backend(id, "unsupported protocol version");
            }
            let remote = backend.remote;
            match &mut backend.role {
                Role::Listener(listener) if !listener.listening => {
                    match proto::result_of(&packet) {
                        Some(proto::RESULT_OK) => listener.listening = true,
                        other => {
                            let reason = format!("listen request failed ({other:?})");
                            return self.drop_backend(id, &reason);
                        }
                    }
                }
                Role::Listener(_) => self.device_message(remote, &packet),
                Role::Request { client, tag, kind } => {
                    let (client, tag, kind) = (*client, *tag, *kind);
                    self.request_answered(id, client, tag, kind, packet);
                }
                Role::Tunnel { .. } => unreachable!("handled above"),
            }
        }
    }

    fn device_message(&mut self, remote: u8, packet: &Packet) {
        match proto::device_event(packet) {
            Some(DeviceEvent::Attached(id, mut device)) => {
                let Some(id) = proto::map_id(remote, id) else {
                    log!(
                        WARNING,
                        "ignoring device with unmappable ID {id:#x} on remote {remote}"
                    );
                    return;
                };
                if packet.payload.len() > MAX_DEVICE_MESSAGE {
                    log!(
                        WARNING,
                        "ignoring oversized device message from remote {remote}"
                    );
                    return;
                }
                let count = self
                    .devices
                    .keys()
                    .filter(|d| proto::split_id(**d).0 == remote);
                if !self.devices.contains_key(&id) && count.count() >= MAX_DEVICES_PER_INSTANCE {
                    log!(
                        WARNING,
                        "too many devices on remote {remote}; ignoring another"
                    );
                    return;
                }
                let value = Value::from(u64::from(id));
                if let Some(Value::Dictionary(props)) = device.get_mut("Properties") {
                    props.insert("DeviceID".into(), value.clone());
                }
                device.insert("DeviceID".into(), value);
                log!(INFO, "device {id:#010x} attached");
                self.broadcast(|proto| proto::encode_attached(proto, id, &device));
                self.devices.insert(id, device);
            }
            Some(DeviceEvent::Detached(id)) => {
                if let Some(id) = proto::map_id(remote, id)
                    && self.devices.remove(&id).is_some()
                {
                    log!(INFO, "device {id:#010x} detached");
                    self.broadcast(|proto| proto::encode_detached(proto, id));
                }
            }
            None => log!(
                DEBUG,
                "ignoring message {} from remote {remote}",
                packet.message
            ),
        }
    }

    fn broadcast(&mut self, encode: impl Fn(u32) -> Vec<u8>) {
        let listening: Vec<_> = self
            .clients
            .iter()
            .filter(|(_, c)| c.state == ClientState::Listening)
            .map(|(id, c)| (*id, c.proto))
            .collect();
        for (id, proto) in listening {
            self.reply(id, encode(proto));
        }
    }

    fn request_answered(
        &mut self,
        id: BackendId,
        client: ClientId,
        tag: u32,
        kind: Request,
        packet: Packet,
    ) {
        if kind == Request::Forward {
            self.backends.remove(&id);
            let reply = proto::encode(packet.version, packet.message, tag, &packet.payload);
            self.reply(client, reply);
            self.resume_client(client);
            return;
        }
        let result = proto::result_of(&packet).unwrap_or(proto::RESULT_CONNREFUSED);
        if result != proto::RESULT_OK {
            self.backends.remove(&id);
            self.finish_request(client, tag, result);
            return;
        }
        let (Some(backend), Some(c)) = (self.backends.get_mut(&id), self.clients.get_mut(&client))
        else {
            self.backends.remove(&id);
            return;
        };
        // Either side may have sent data already.
        backend.role = Role::Tunnel { client, eof: false };
        backend.conn.output.append(&mut c.conn.input);
        c.state = ClientState::Tunnel(id);
        c.conn
            .output
            .extend(proto::encode_result(c.proto, tag, result));
        c.conn.output.append(&mut backend.conn.input);
        self.flush_client(client);
        self.flush_backend(id);
    }

    fn flush_backend(&mut self, id: BackendId) {
        let Some(backend) = self.backends.get_mut(&id) else {
            return;
        };
        if let Err(e) = backend.conn.flush() {
            return self.drop_backend(id, &format!("write failed: {e}"));
        }
        if let Role::Tunnel { client, .. } = backend.role {
            self.settle(client);
        }
    }

    /// Handles the end of a backend connection.
    fn drop_backend(&mut self, id: BackendId, reason: &str) {
        let Some(backend) = self.backends.get_mut(&id) else {
            return;
        };
        match &mut backend.role {
            Role::Tunnel { client, eof } => {
                // Data for the client may still be queued.
                *eof = true;
                backend.conn.output.clear();
                let client = *client;
                self.settle(client);
            }
            Role::Request { client, tag, .. } => {
                let (client, tag) = (*client, *tag);
                log!(
                    ERROR,
                    "request to remote {} failed: {reason}",
                    backend.remote
                );
                self.backends.remove(&id);
                self.finish_request(client, tag, proto::RESULT_CONNREFUSED);
            }
            Role::Listener(listener) => {
                let remote = backend.remote;
                let requester = listener.requester.take();
                match &listener.endpoint {
                    Some(e) => log!(NOTICE, "remote {:?} port {} gone: {reason}", e.host, e.port),
                    None => {
                        log!(WARNING, "local usbmuxd gone: {reason}");
                        self.local_retry = Some(Instant::now() + LOCAL_RETRY);
                    }
                }
                self.backends.remove(&id);
                let gone: Vec<_> = self
                    .devices
                    .keys()
                    .copied()
                    .filter(|d| proto::split_id(*d).0 == remote)
                    .collect();
                for device in gone {
                    self.devices.remove(&device);
                    self.broadcast(|proto| proto::encode_detached(proto, device));
                }
                // The listener is gone, so this cannot recurse any further.
                let related: Vec<_> = self
                    .backends
                    .iter()
                    .filter(|(_, b)| b.remote == remote && !matches!(b.role, Role::Listener(_)))
                    .map(|(id, _)| *id)
                    .collect();
                for id in related {
                    self.drop_backend(id, reason);
                }
                if let Some((client, tag)) = requester {
                    self.finish_request(client, tag, proto::RESULT_CONNREFUSED);
                }
            }
        }
    }

    // ---- Clients ----

    fn accept(&mut self) {
        while self.clients.len() < MAX_CLIENTS {
            match self.listener.accept() {
                Ok((stream, _)) => {
                    if let Err(e) = stream.set_nonblocking(true) {
                        log!(ERROR, "cannot configure client connection: {e}");
                        continue;
                    }
                    let id = self.new_id();
                    log!(INFO, "client {id} connected");
                    self.clients.insert(
                        id,
                        Client {
                            conn: Conn::new(stream.into()),
                            state: ClientState::Command,
                            proto: 0,
                            info: ClientInfo::default(),
                            deadline: None,
                        },
                    );
                }
                Err(e) if e.kind() == ErrorKind::WouldBlock => return,
                Err(e) if e.kind() == ErrorKind::Interrupted => {}
                Err(e) => {
                    // Most likely out of descriptors; give it time to pass.
                    log!(ERROR, "accept failed: {e}");
                    self.accept_retry = Some(Instant::now() + Duration::from_secs(1));
                    return;
                }
            }
        }
    }

    fn client_ready(&mut self, id: ClientId, revents: i16) {
        if revents & libc::POLLOUT != 0 {
            self.flush_client(id);
        }
        if revents & !libc::POLLOUT == 0 {
            return;
        }
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        let hangup = revents & (libc::POLLHUP | libc::POLLERR | libc::POLLNVAL) != 0;
        if matches!(client.state, ClientState::Waiting(_) | ClientState::Closing) {
            if hangup {
                self.close_client(id);
            }
            return;
        }
        let n = match client.conn.read(&mut self.scratch) {
            Ok(None) if !hangup => return,
            Ok(Some(n)) if n > 0 => n,
            _ => {
                if let ClientState::Tunnel(_) = client.state {
                    // Deliver what the client sent before closing.
                    client.deadline = Some(Instant::now() + DRAIN_TIMEOUT);
                    client.conn.output.clear();
                    self.settle(id);
                } else {
                    self.close_client(id);
                }
                return;
            }
        };
        if let ClientState::Tunnel(backend) = client.state {
            if let Some(b) = self.backends.get_mut(&backend) {
                b.conn.output.extend_from_slice(&self.scratch[..n]);
                self.flush_backend(backend);
            }
        } else {
            client.conn.input.extend_from_slice(&self.scratch[..n]);
            self.process_client(id);
        }
    }

    fn process_client(&mut self, id: ClientId) {
        while let Some(client) = self.clients.get_mut(&id) {
            if !matches!(client.state, ClientState::Command | ClientState::Listening) {
                return;
            }
            match proto::take_packet(&mut client.conn.input, proto::MAX_CLIENT_MESSAGE) {
                Ok(Some(packet)) => self.command(id, packet),
                Ok(None) => return,
                Err(e) => {
                    log!(INFO, "client {id}: {e}");
                    return self.close_client(id);
                }
            }
        }
    }

    /// Queues a message for a client and tries to send it.
    fn reply(&mut self, id: ClientId, message: Vec<u8>) {
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        if client.conn.output.len() + message.len() > MAX_REPLY_BACKLOG {
            log!(
                WARNING,
                "client {id} does not read its replies; disconnecting it"
            );
            return self.close_client(id);
        }
        client.conn.output.extend(message);
        self.flush_client(id);
    }

    fn reply_result(&mut self, id: ClientId, tag: u32, result: u32) {
        if let Some(client) = self.clients.get(&id) {
            let message = proto::encode_result(client.proto, tag, result);
            self.reply(id, message);
        }
    }

    /// Answers the request a client was waiting for.
    fn finish_request(&mut self, id: ClientId, tag: u32, result: u32) {
        self.reply_result(id, tag, result);
        self.resume_client(id);
    }

    fn resume_client(&mut self, id: ClientId) {
        if let Some(client) = self.clients.get_mut(&id)
            && matches!(client.state, ClientState::Waiting(_))
        {
            client.state = ClientState::Command;
            self.process_client(id);
        }
    }

    /// Reports an error after which the client's stream cannot be trusted.
    fn reject(&mut self, id: ClientId, tag: u32) {
        if let Some(client) = self.clients.get_mut(&id) {
            client.state = ClientState::Closing;
            client.deadline = Some(Instant::now() + DRAIN_TIMEOUT);
            self.reply_result(id, tag, proto::RESULT_BADCOMMAND);
        }
    }

    fn flush_client(&mut self, id: ClientId) {
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        if client.conn.flush().is_err() {
            return self.close_client(id);
        }
        match client.state {
            ClientState::Closing if client.conn.output.is_empty() => self.close_client(id),
            ClientState::Tunnel(_) => self.settle(id),
            _ => {}
        }
    }

    /// Closes a tunnel once one side has ended and its data was delivered.
    fn settle(&mut self, id: ClientId) {
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        let ClientState::Tunnel(backend_id) = client.state else {
            return;
        };
        let Some(backend) = self.backends.get(&backend_id) else {
            return self.close_client(id);
        };
        if matches!(backend.role, Role::Tunnel { eof: true, .. }) {
            if client.conn.output.is_empty() {
                self.close_client(id);
            } else if client.deadline.is_none() {
                client.deadline = Some(Instant::now() + DRAIN_TIMEOUT);
            }
        } else if client.deadline.is_some() && backend.conn.output.is_empty() {
            self.close_client(id);
        }
    }

    fn close_client(&mut self, id: ClientId) {
        let Some(client) = self.clients.remove(&id) else {
            return;
        };
        log!(INFO, "client {id} disconnected");
        if let ClientState::Waiting(backend) | ClientState::Tunnel(backend) = client.state {
            // An instance being added stays, even if nobody waits for it.
            let listener = |b: &Backend| matches!(b.role, Role::Listener(_));
            if self.backends.get(&backend).is_some_and(|b| !listener(b)) {
                self.backends.remove(&backend);
            }
        }
    }

    // ---- Commands ----

    fn command(&mut self, id: ClientId, packet: Packet) {
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        let tag = packet.tag;
        if client.state != ClientState::Command {
            log!(ERROR, "client {id} sent a command while listening");
            return self.reject(id, tag);
        }
        if packet.version > 1 {
            log!(
                INFO,
                "client {id} uses unsupported version {}",
                packet.version
            );
            return self.reply_result(id, tag, proto::RESULT_BADVERSION);
        }
        let result = match packet.message {
            proto::MSG_PLIST => {
                client.proto = 1;
                let Some(dict) = proto::parse_plist(&packet.payload) else {
                    log!(ERROR, "client {id} sent an invalid plist");
                    return self.reject(id, tag);
                };
                client.info = client_info(&dict);
                self.plist_command(id, tag, dict)
            }
            proto::MSG_LISTEN => {
                self.listen(id, tag);
                Ok(())
            }
            proto::MSG_CONNECT => match proto::decode_connect(&packet.payload) {
                Some(dict) => self.connect_device(id, tag, dict),
                None => Err(proto::RESULT_BADCOMMAND),
            },
            _ => Err(proto::RESULT_BADCOMMAND),
        };
        if let Err(code) = result {
            log!(
                INFO,
                "client {id}: message {} failed with code {code}",
                packet.message
            );
            self.reply_result(id, tag, code);
        }
    }

    fn plist_command(&mut self, id: ClientId, tag: u32, dict: Dictionary) -> Result<(), u32> {
        let kind = proto::get_str(&dict, "MessageType").ok_or(proto::RESULT_BADCOMMAND)?;
        log!(DEBUG, "client {id}: {kind:?}");
        match kind {
            "Listen" => self.listen(id, tag),
            "Connect" => return self.connect_device(id, tag, dict),
            "ListDevices" => {
                let devices = self
                    .devices
                    .values()
                    .cloned()
                    .map(Value::Dictionary)
                    .collect();
                self.reply_value(id, tag, "DeviceList", Value::Array(devices));
            }
            "ListListeners" => {
                let listeners = self.listener_list();
                self.reply_value(id, tag, "ListenerList", listeners);
            }
            "Instances" => {
                let instances = self.instances();
                self.reply_value(id, tag, "Instances", instances);
            }
            "ReadBUID" => {
                // As in the original, ask the instance of the first device.
                let remote = self
                    .devices
                    .keys()
                    .next()
                    .map_or(0, |d| proto::split_id(*d).0);
                return self.forward(id, tag, remote, Request::Forward, proto::request(kind));
            }
            "ReadPairRecord" | "SavePairRecord" | "DeletePairRecord" => {
                return self.pair_record(id, tag, dict);
            }
            "AddInstance" => {
                let (host, port) = host_and_port(&dict)?;
                let backend = self.add_remote(None, host, port, Some((id, tag)))?;
                if let Some(client) = self.clients.get_mut(&id) {
                    client.state = ClientState::Waiting(backend);
                }
            }
            "RemoveInstance" => {
                let (host, port) = host_and_port(&dict)?;
                if !self.remove_remote(|e| e.host == host && e.port == port) {
                    return Err(proto::RESULT_BADDEV);
                }
                self.reply_result(id, tag, proto::RESULT_OK);
            }
            _ => return Err(proto::RESULT_BADCOMMAND),
        }
        Ok(())
    }

    fn reply_value(&mut self, id: ClientId, tag: u32, key: &str, value: Value) {
        let mut dict = Dictionary::new();
        dict.insert(key.into(), value);
        self.reply(id, proto::encode_plist(tag, dict));
    }

    fn listen(&mut self, id: ClientId, tag: u32) {
        let Some(client) = self.clients.get_mut(&id) else {
            return;
        };
        client.state = ClientState::Listening;
        let proto = client.proto;
        let mut message = proto::encode_result(proto, tag, proto::RESULT_OK);
        for (device_id, device) in &self.devices {
            message.extend(proto::encode_attached(proto, *device_id, device));
        }
        self.reply(id, message);
    }

    fn connect_device(&mut self, id: ClientId, tag: u32, mut dict: Dictionary) -> Result<(), u32> {
        let device = proto::get_u32(&dict, "DeviceID").ok_or(proto::RESULT_BADDEV)?;
        proto::get_u16(&dict, "PortNumber").ok_or(proto::RESULT_BADCOMMAND)?;
        let (remote, device) = proto::split_id(device);
        dict.insert("DeviceID".into(), Value::from(u64::from(device)));
        self.forward(id, tag, remote, Request::Connect, dict)
    }

    /// Pair records are handled by the instance the device is attached to, or
    /// by the local usbmuxd if it is not attached.
    fn pair_record(&mut self, id: ClientId, tag: u32, mut dict: Dictionary) -> Result<(), u32> {
        let record = proto::get_str(&dict, "PairRecordID").ok_or(proto::RESULT_BADCOMMAND)?;
        let remote = self
            .devices
            .iter()
            .find(|(_, device)| proto::serial(device) == Some(record))
            .map_or(0, |(device, _)| proto::split_id(*device).0);
        if let Some(device) = proto::get_u32(&dict, "DeviceID") {
            let device = proto::split_id(device).1;
            dict.insert("DeviceID".into(), Value::from(u64::from(device)));
        }
        self.forward(id, tag, remote, Request::Forward, dict)
    }

    fn listener_list(&self) -> Value {
        let entries = self
            .clients
            .iter()
            .filter(|(_, c)| c.state == ClientState::Listening)
            .map(|(id, c)| {
                let name = c.info.prog_name.as_deref().unwrap_or("unknown");
                let mut entry = Dictionary::new();
                entry.insert("Blacklisted".into(), Value::from(false));
                if let Some(bundle) = &c.info.bundle_id {
                    entry.insert("BundleID".into(), Value::from(bundle.as_str()));
                }
                entry.insert("ConnType".into(), Value::from(0u64));
                entry.insert("ID String".into(), Value::from(format!("{id}-{name}")));
                entry.insert("ProgName".into(), Value::from(name));
                let version = u64::from(c.info.library_version);
                entry.insert("kLibUSBMuxVersion".into(), Value::from(version));
                Value::Dictionary(entry)
            })
            .collect();
        Value::Array(entries)
    }

    fn instances(&self) -> Value {
        let mut instances = Dictionary::new();
        for backend in self.backends.values() {
            let Role::Listener(listener) = &backend.role else {
                continue;
            };
            if !listener.listening {
                continue;
            }
            let mut entry = Dictionary::new();
            entry.insert("IsUnix".into(), Value::from(listener.endpoint.is_none()));
            if let Some(e) = &listener.endpoint {
                entry.insert(
                    "ServiceName".into(),
                    Value::from(e.service.as_ref().unwrap_or(&e.host).as_str()),
                );
                entry.insert("Host".into(), Value::from(e.host.as_str()));
                entry.insert("Port".into(), Value::from(u64::from(e.port)));
            }
            let serials: Vec<Value> = self
                .devices
                .iter()
                .filter(|(id, _)| proto::split_id(**id).0 == backend.remote)
                .filter_map(|(_, device)| proto::serial(device).map(Value::from))
                .collect();
            entry.insert("DeviceCount".into(), Value::from(serials.len() as u64));
            entry.insert("Devices".into(), Value::Array(serials));
            instances.insert(backend.remote.to_string(), Value::Dictionary(entry));
        }
        Value::Dictionary(instances)
    }
}

fn client_info(dict: &Dictionary) -> ClientInfo {
    let text =
        |key| proto::get_str(dict, key).map(|s| s.chars().take(MAX_INFO_CHARS).collect::<String>());
    ClientInfo {
        bundle_id: text("BundleID"),
        prog_name: text("ProgName"),
        library_version: proto::get_u32(dict, "kLibUSBMuxVersion").unwrap_or(0),
    }
}

fn host_and_port(dict: &Dictionary) -> Result<(String, u16), u32> {
    let host = proto::get_str(dict, "HostAddress").ok_or(proto::RESULT_BADCOMMAND)?;
    let port = proto::get_u16(dict, "PortNumber").ok_or(proto::RESULT_BADCOMMAND)?;
    Ok((host.to_owned(), port))
}

fn spawn(name: &str, f: impl FnOnce() + Send + 'static) -> bool {
    match std::thread::Builder::new().name(name.into()).spawn(f) {
        Ok(_) => true,
        Err(e) => {
            log!(ERROR, "cannot start {name} thread: {e}");
            false
        }
    }
}

fn connect_unix(path: &std::path::Path) -> io::Result<OwnedFd> {
    let stream = UnixStream::connect(path)?;
    stream.set_nonblocking(true)?;
    Ok(stream.into())
}

/// Tries every address of `host` until `timeout` has passed. Name resolution
/// has its own, system-defined timeout.
fn connect_tcp(host: &str, port: u16, timeout: Duration) -> io::Result<TcpStream> {
    let addresses = (host, port).to_socket_addrs()?;
    let deadline = Instant::now() + timeout;
    let mut error = io::Error::new(ErrorKind::NotFound, "host has no address");
    for address in addresses {
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            break;
        }
        match TcpStream::connect_timeout(&address, left) {
            Ok(stream) => {
                stream.set_nodelay(true)?;
                stream.set_nonblocking(true)?;
                return Ok(stream);
            }
            Err(e) => error = e,
        }
    }
    Err(error)
}
