// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Runs the real binaries against mock usbmuxd servers on temporary Unix
//! sockets and localhost TCP ports. Never touches the system's usbmuxd.

use mor_usbfluxd::proto::{self, DeviceEvent, Packet};
use plist::{Dictionary, Value};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Output, Stdio};
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

const PATIENCE: Duration = Duration::from_secs(10);

struct TempDir(PathBuf);

impl TempDir {
    fn new() -> Self {
        static COUNT: AtomicU32 = AtomicU32::new(0);
        let n = COUNT.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!("mor{}-{n}", std::process::id()));
        std::fs::create_dir(&path).unwrap();
        Self(path)
    }

    fn join(&self, name: &str) -> PathBuf {
        self.0.join(name)
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

trait Stream: Read + Write + Send {
    fn boxed_clone(&self) -> Box<dyn Stream>;
    fn close(&self);
}

impl Stream for UnixStream {
    fn boxed_clone(&self) -> Box<dyn Stream> {
        Box::new(self.try_clone().unwrap())
    }
    fn close(&self) {
        let _ = self.shutdown(std::net::Shutdown::Both);
    }
}

impl Stream for TcpStream {
    fn boxed_clone(&self) -> Box<dyn Stream> {
        Box::new(self.try_clone().unwrap())
    }
    fn close(&self) {
        let _ = self.shutdown(std::net::Shutdown::Both);
    }
}

fn read_packet(stream: &mut (impl Read + ?Sized)) -> Option<Packet> {
    let mut data = vec![0; proto::HEADER_LEN];
    stream.read_exact(&mut data).ok()?;
    let len = proto::u32_at(&data, 0).unwrap() as usize;
    data.resize(len, 0);
    stream.read_exact(&mut data[proto::HEADER_LEN..]).ok()?;
    proto::take_packet(&mut data, usize::MAX).unwrap()
}

fn attached(id: u32, serial: &str) -> Dictionary {
    let mut props = Dictionary::new();
    props.insert("ConnectionType".into(), Value::from("USB"));
    props.insert("DeviceID".into(), Value::from(u64::from(id)));
    props.insert("ProductID".into(), Value::from(0x12a8u64));
    props.insert("LocationID".into(), Value::from(77u64));
    props.insert("SerialNumber".into(), Value::from(serial));
    let mut dict = proto::message("Attached");
    dict.insert("DeviceID".into(), Value::from(u64::from(id)));
    dict.insert("Properties".into(), Value::Dictionary(props));
    dict
}

/// A usbmuxd with one device whose ID is 1. Connecting to port 7 of the device
/// yields a greeting followed by an echo of everything sent.
struct Mock {
    name: &'static str,
    requests: Mutex<Vec<Dictionary>>,
    listeners: Mutex<Vec<Box<dyn Stream>>>,
}

impl Mock {
    fn new(name: &'static str) -> Arc<Self> {
        Arc::new(Self {
            name,
            requests: Mutex::default(),
            listeners: Mutex::default(),
        })
    }

    fn unix(name: &'static str, path: &Path) -> Arc<Self> {
        let mock = Self::new(name);
        let listener = UnixListener::bind(path).unwrap();
        let server = mock.clone();
        thread::spawn(move || {
            for stream in listener.incoming().flatten() {
                let server = server.clone();
                thread::spawn(move || server.serve(Box::new(stream)));
            }
        });
        mock
    }

    fn tcp(name: &'static str) -> (Arc<Self>, u16) {
        let mock = Self::new(name);
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        let server = mock.clone();
        thread::spawn(move || {
            for stream in listener.incoming().flatten() {
                let server = server.clone();
                thread::spawn(move || server.serve(Box::new(stream)));
            }
        });
        (mock, port)
    }

    fn serve(&self, mut stream: Box<dyn Stream>) {
        while let Some(packet) = read_packet(&mut *stream) {
            let dict = proto::parse_plist(&packet.payload).unwrap();
            let kind = proto::get_str(&dict, "MessageType").unwrap().to_owned();
            self.requests.lock().unwrap().push(dict.clone());
            let ok = proto::encode_result(1, packet.tag, 0);
            match kind.as_str() {
                "Listen" => {
                    let mut out = ok;
                    out.extend(proto::encode_plist(0, attached(1, self.name)));
                    stream.write_all(&out).unwrap();
                    self.listeners.lock().unwrap().push(stream.boxed_clone());
                }
                "Connect" if proto::get_u32(&dict, "DeviceID") != Some(1) => {
                    stream
                        .write_all(&proto::encode_result(1, packet.tag, 2))
                        .unwrap();
                }
                "Connect" if proto::get_u16(&dict, "PortNumber") != Some(7u16.to_be()) => {
                    stream
                        .write_all(&proto::encode_result(1, packet.tag, 3))
                        .unwrap();
                }
                "Connect" => {
                    let mut out = ok;
                    out.extend_from_slice(self.name.as_bytes());
                    stream.write_all(&out).unwrap();
                    let mut buf = [0; 4096];
                    while let Ok(n @ 1..) = stream.read(&mut buf) {
                        if stream.write_all(&buf[..n]).is_err() {
                            break;
                        }
                    }
                    return;
                }
                "ReadBUID" | "ReadPairRecord" => {
                    let mut reply = Dictionary::new();
                    reply.insert("From".into(), Value::from(self.name));
                    stream
                        .write_all(&proto::encode_plist(packet.tag, reply))
                        .unwrap();
                }
                _ => stream.write_all(&ok).unwrap(),
            }
        }
    }

    fn requests(&self, kind: &str) -> Vec<Dictionary> {
        let requests = self.requests.lock().unwrap();
        requests
            .iter()
            .filter(|r| proto::get_str(r, "MessageType") == Some(kind))
            .cloned()
            .collect()
    }

    /// Sends raw bytes to everyone listening for devices.
    fn notify(&self, data: &[u8]) {
        for stream in self.listeners.lock().unwrap().iter_mut() {
            let _ = stream.write_all(data);
        }
    }

    fn drop_listeners(&self) {
        for stream in self.listeners.lock().unwrap().drain(..) {
            stream.close();
        }
    }
}

struct Daemon {
    child: Child,
    socket: PathBuf,
}

impl Daemon {
    fn spawn(socket: &Path, args: &[&str]) -> Self {
        let child = Command::new(env!("CARGO_BIN_EXE_mor-usbfluxd"))
            .args(["-f", "-m", "-s", socket.to_str().unwrap()])
            .args(args)
            .stderr(Stdio::null())
            .spawn()
            .unwrap();
        Self {
            child,
            socket: socket.into(),
        }
    }

    /// Waits until the given number of devices is available.
    fn wait_devices(&mut self, count: usize) -> Vec<Dictionary> {
        eventually(|| {
            assert!(self.child.try_wait().unwrap().is_none(), "daemon exited");
            let list = self.try_devices()?;
            (list.len() == count).then_some(list)
        })
    }

    fn try_devices(&self) -> Option<Vec<Dictionary>> {
        let mut client = Client::try_connect(&self.socket)?;
        let reply = client.request(proto::request("ListDevices"));
        let list = reply.get("DeviceList")?.as_array()?;
        Some(
            list.iter()
                .filter_map(Value::as_dictionary)
                .cloned()
                .collect(),
        )
    }

    fn signal(&mut self, signal: i32) -> std::process::ExitStatus {
        // SAFETY: signals our own child, which has not been waited for.
        unsafe { libc::kill(self.child.id() as i32, signal) };
        self.child.wait().unwrap()
    }

    fn ctl(&self, args: &[&str]) -> Output {
        Command::new(env!("CARGO_BIN_EXE_mor-usbfluxctl"))
            .args(["-s", self.socket.to_str().unwrap()])
            .args(args)
            .output()
            .unwrap()
    }
}

impl Drop for Daemon {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

fn eventually<T>(mut f: impl FnMut() -> Option<T>) -> T {
    let start = Instant::now();
    loop {
        if let Some(value) = f() {
            return value;
        }
        assert!(start.elapsed() < PATIENCE, "timed out");
        thread::sleep(Duration::from_millis(20));
    }
}

struct Client(UnixStream);

impl Client {
    fn try_connect(socket: &Path) -> Option<Self> {
        let stream = UnixStream::connect(socket).ok()?;
        stream.set_read_timeout(Some(PATIENCE)).unwrap();
        stream.set_write_timeout(Some(PATIENCE)).unwrap();
        Some(Self(stream))
    }

    fn connect(daemon: &Daemon) -> Self {
        Self::try_connect(&daemon.socket).unwrap()
    }

    fn send(&mut self, data: &[u8]) {
        self.0.write_all(data).unwrap();
    }

    fn packet(&mut self) -> Packet {
        read_packet(&mut self.0).expect("connection closed")
    }

    fn request(&mut self, dict: Dictionary) -> Dictionary {
        self.send(&proto::encode_plist(42, dict));
        let packet = self.packet();
        assert_eq!((packet.version, packet.tag), (1, 42));
        proto::parse_plist(&packet.payload).unwrap()
    }

    fn result(&mut self, dict: Dictionary) -> u32 {
        proto::get_u32(&self.request(dict), "Number").unwrap()
    }

    fn text(&mut self, len: usize) -> String {
        let mut buf = vec![0; len];
        self.0.read_exact(&mut buf).unwrap();
        String::from_utf8(buf).unwrap()
    }

    fn assert_closed(&mut self) {
        let mut rest = Vec::new();
        // A reset is as good as an orderly end.
        match self.0.read_to_end(&mut rest) {
            Ok(_) => {}
            Err(e) => assert_eq!(e.kind(), std::io::ErrorKind::ConnectionReset),
        }
    }
}

fn connect_request(device: u32, port: u16) -> Dictionary {
    let mut dict = proto::request("Connect");
    dict.insert("DeviceID".into(), Value::from(u64::from(device)));
    dict.insert("PortNumber".into(), Value::from(u64::from(port.to_be())));
    dict
}

fn pair_request(kind: &str, record: &str, device: u32) -> Dictionary {
    let mut dict = proto::request(kind);
    dict.insert("PairRecordID".into(), Value::from(record));
    dict.insert("DeviceID".into(), Value::from(u64::from(device)));
    dict
}

const LOCAL_ID: u32 = 1;
const REMOTE_ID: u32 = 0x0100_0001;

struct Setup {
    daemon: Daemon,
    local: Arc<Mock>,
    remote: Arc<Mock>,
    port: u16,
    _dir: TempDir,
}

/// A daemon with one local and one remote instance.
fn setup() -> Setup {
    let dir = TempDir::new();
    let local_path = dir.join("local");
    let local = Mock::unix("LOCAL-UDID", &local_path);
    let (remote, port) = Mock::tcp("REMOTE-UDID");
    let mut daemon = Daemon::spawn(
        &dir.join("mux"),
        &[
            "-l",
            local_path.to_str().unwrap(),
            "-r",
            &format!("127.0.0.1:{port}"),
        ],
    );
    daemon.wait_devices(2);
    Setup {
        daemon,
        local,
        remote,
        port,
        _dir: dir,
    }
}

#[test]
fn devices_are_merged_with_distinct_ids() {
    let mut s = setup();
    let devices = s.daemon.wait_devices(2);
    let ids: Vec<_> = devices
        .iter()
        .map(|d| {
            let props = d.get("Properties").unwrap().as_dictionary().unwrap();
            assert_eq!(
                proto::get_u32(d, "DeviceID"),
                proto::get_u32(props, "DeviceID")
            );
            assert_eq!(proto::get_u32(props, "LocationID"), Some(77));
            (
                proto::get_u32(d, "DeviceID").unwrap(),
                proto::serial(d).unwrap(),
            )
        })
        .collect();
    assert_eq!(ids, [(LOCAL_ID, "LOCAL-UDID"), (REMOTE_ID, "REMOTE-UDID")]);
}

#[test]
fn connections_are_proxied_to_the_right_instance() {
    let s = setup();
    // Several times the size of all buffers on the way.
    let data: Vec<u8> = (0..8_000_000u32).map(|i| (i % 251) as u8).collect();
    thread::scope(|scope| {
        for (id, name) in [(LOCAL_ID, "LOCAL-UDID"), (REMOTE_ID, "REMOTE-UDID")] {
            let (s, data) = (&s, &data);
            scope.spawn(move || {
                let mut client = Client::connect(&s.daemon);
                assert_eq!(client.result(connect_request(id, 7)), 0);
                assert_eq!(client.text(name.len()), name);
                let mut writer = client.0.try_clone().unwrap();
                scope.spawn(move || writer.write_all(data).unwrap());
                let mut echoed = vec![0; data.len()];
                client.0.read_exact(&mut echoed).unwrap();
                assert!(echoed == *data, "data was corrupted");
            });
        }
    });
    // Each instance saw exactly one request, with its own device ID.
    for mock in [&s.local, &s.remote] {
        let requests = mock.requests("Connect");
        assert_eq!(requests.len(), 1);
        assert_eq!(proto::get_u32(&requests[0], "DeviceID"), Some(1));
    }
}

#[test]
fn data_sent_along_with_a_connect_request_is_forwarded() {
    let s = setup();
    let mut client = Client::connect(&s.daemon);
    let mut data = proto::encode_plist(1, connect_request(REMOTE_ID, 7));
    data.extend_from_slice(b"early");
    client.send(&data);
    assert_eq!(proto::result_of(&client.packet()), Some(0));
    assert_eq!(client.text(16), "REMOTE-UDIDearly");
}

#[test]
fn failed_connects_are_reported_and_leave_the_client_usable() {
    let s = setup();
    let mut client = Client::connect(&s.daemon);
    assert_eq!(client.result(connect_request(REMOTE_ID, 8)), 3);
    assert_eq!(client.result(connect_request(REMOTE_ID + 1, 7)), 2);
    assert_eq!(client.result(connect_request(0x0900_0001, 7)), 2);
    assert_eq!(client.result(connect_request(REMOTE_ID, 7)), 0);
}

#[test]
fn binary_protocol_clients_are_served() {
    let s = setup();
    let mut client = Client::connect(&s.daemon);
    client.send(&proto::encode(0, proto::MSG_LISTEN, 9, b""));
    let result = client.packet();
    assert_eq!(
        (result.version, result.message, result.tag),
        (0, proto::MSG_RESULT, 9)
    );
    assert_eq!(result.payload, [0; 4]);
    for (id, name) in [(LOCAL_ID, "LOCAL-UDID"), (REMOTE_ID, "REMOTE-UDID")] {
        let Some(DeviceEvent::Attached(got, dict)) = proto::device_event(&client.packet()) else {
            panic!("expected a device");
        };
        assert_eq!((got, proto::serial(&dict)), (id, Some(name)));
    }
    let mut client = Client::connect(&s.daemon);
    let mut payload = REMOTE_ID.to_le_bytes().to_vec();
    payload.extend_from_slice(&7u16.to_be_bytes());
    payload.extend_from_slice(&[0, 0]);
    client.send(&proto::encode(0, proto::MSG_CONNECT, 3, &payload));
    let result = client.packet();
    assert_eq!(
        (result.message, result.payload),
        (proto::MSG_RESULT, vec![0; 4])
    );
    assert_eq!(client.text(11), "REMOTE-UDID");
}

#[test]
fn pair_records_are_routed_by_device() {
    let s = setup();
    let mut client = Client::connect(&s.daemon);
    for (record, from) in [
        ("REMOTE-UDID", "REMOTE-UDID"),
        ("LOCAL-UDID", "LOCAL-UDID"),
        ("other", "LOCAL-UDID"),
    ] {
        let reply = client.request(pair_request("ReadPairRecord", record, 0));
        assert_eq!(proto::get_str(&reply, "From"), Some(from));
    }
    let mut save = pair_request("SavePairRecord", "REMOTE-UDID", REMOTE_ID);
    save.insert("PairRecordData".into(), Value::Data(vec![1, 2, 3]));
    assert_eq!(client.result(save), 0);
    let saved = s.remote.requests("SavePairRecord").remove(0);
    assert_eq!(proto::get_u32(&saved, "DeviceID"), Some(1));
    assert_eq!(
        saved.get("PairRecordData"),
        Some(&Value::Data(vec![1, 2, 3]))
    );
    assert_eq!(
        client.result(pair_request("DeletePairRecord", "LOCAL-UDID", 1)),
        0
    );
    assert_eq!(s.local.requests("DeletePairRecord").len(), 1);
    assert_eq!(
        proto::get_str(&client.request(proto::request("ReadBUID")), "From"),
        Some("LOCAL-UDID")
    );
}

#[test]
fn losing_a_remote_detaches_its_devices_and_connections() {
    let mut s = setup();
    let mut listener = Client::connect(&s.daemon);
    listener.send(&proto::encode_plist(1, proto::request("Listen")));
    for _ in 0..3 {
        listener.packet();
    }
    let mut tunnel = Client::connect(&s.daemon);
    assert_eq!(tunnel.result(connect_request(REMOTE_ID, 7)), 0);
    s.remote.drop_listeners();
    assert_eq!(
        proto::device_event(&listener.packet()),
        Some(DeviceEvent::Detached(REMOTE_ID))
    );
    tunnel.assert_closed();
    assert_eq!(
        proto::serial(&s.daemon.wait_devices(1)[0]),
        Some("LOCAL-UDID")
    );
}

#[test]
fn control_tool_manages_instances() {
    let mut s = setup();
    let address = format!("127.0.0.1:{}", s.port);
    let out = |o: &Output| String::from_utf8(o.stdout.clone()).unwrap();
    let list = s.daemon.ctl(&["list"]);
    assert!(list.status.success());
    assert_eq!(
        out(&list),
        format!("0: Local (1)\n\tLOCAL-UDID\n1: {address} (1)\n\tREMOTE-UDID\n")
    );
    assert!(out(&s.daemon.ctl(&["list", "xml"])).contains("<key>Instances</key>"));
    assert!(out(&s.daemon.ctl(&["devices"])).contains("0x01000001\tREMOTE-UDID\n"));

    assert_eq!(s.daemon.ctl(&["add", &address]).status.code(), Some(2));
    assert_eq!(out(&s.daemon.ctl(&["del", &address])), "SUCCESS\n");
    s.daemon.wait_devices(1);
    assert_eq!(s.daemon.ctl(&["del", &address]).status.code(), Some(2));
    assert_eq!(out(&s.daemon.ctl(&["add", &address])), "SUCCESS\n");
    s.daemon.wait_devices(2);

    let unused = TcpListener::bind("127.0.0.1:0")
        .unwrap()
        .local_addr()
        .unwrap();
    assert_eq!(
        s.daemon.ctl(&["add", &unused.to_string()]).status.code(),
        Some(3)
    );

    let mut listener = Client::connect(&s.daemon);
    listener.send(&proto::encode_plist(1, proto::request("Listen")));
    listener.packet();
    assert!(out(&s.daemon.ctl(&["listeners"])).contains("<string>mor-usbfluxd</string>"));
}

#[test]
fn malformed_client_input_is_survived() {
    let mut s = setup();
    // Impossible lengths end the connection.
    for length in [0u32, 15, 0x10001, u32::MAX] {
        let mut client = Client::connect(&s.daemon);
        let mut data = proto::encode(1, 8, 1, b"");
        data[..4].copy_from_slice(&length.to_le_bytes());
        client.send(&data);
        client.assert_closed();
    }
    // Broken plists are answered with an error first.
    let mut client = Client::connect(&s.daemon);
    client.send(&proto::encode(1, proto::MSG_PLIST, 5, b"<plist><dict>"));
    assert_eq!(
        proto::result_of(&client.packet()),
        Some(proto::RESULT_BADCOMMAND)
    );
    client.assert_closed();
    // Incomplete or unknown requests leave the connection open.
    let mut client = Client::connect(&s.daemon);
    client.send(&proto::encode(0, proto::MSG_CONNECT, 5, &[1, 0]));
    assert_eq!(
        proto::result_of(&client.packet()),
        Some(proto::RESULT_BADCOMMAND)
    );
    client.send(&proto::encode(7, proto::MSG_LISTEN, 5, b""));
    assert_eq!(
        proto::result_of(&client.packet()),
        Some(proto::RESULT_BADVERSION)
    );
    for kind in [
        "Nonsense",
        "AddInstance",
        "RemoveInstance",
        "ReadPairRecord",
    ] {
        assert_eq!(
            client.result(proto::message(kind)),
            proto::RESULT_BADCOMMAND
        );
    }
    assert_eq!(
        client.result(proto::message("Connect")),
        proto::RESULT_BADDEV
    );
    // A client that vanishes in the middle of a message or connect.
    Client::connect(&s.daemon).send(&proto::encode(1, 8, 1, &[0; 100])[..50]);
    Client::connect(&s.daemon).send(&proto::encode_plist(1, connect_request(REMOTE_ID, 7)));
    s.daemon.wait_devices(2);
}

#[test]
fn malformed_remote_input_only_affects_that_remote() {
    let mut s = setup();
    let address = format!("127.0.0.1:{}", s.port);
    // Well-framed but meaningless messages, and devices that cannot be mapped.
    s.remote
        .notify(&proto::encode(1, proto::MSG_PLIST, 0, b"junk"));
    s.remote
        .notify(&proto::encode(1, proto::MSG_DEVICE_ADD, 0, &[1; 10]));
    s.remote.notify(&proto::encode(1, 99, 0, b""));
    s.remote
        .notify(&proto::encode_plist(0, attached(0x0100_0000, "BIG-ID")));
    s.remote
        .notify(&proto::encode_plist(0, attached(2, &"x".repeat(100_000))));
    s.remote
        .notify(&proto::encode_plist(0, attached(3, "THIRD")));
    assert_eq!(proto::serial(&s.daemon.wait_devices(3)[2]), Some("THIRD"));
    // More devices than are accepted from one instance.
    for id in 10..400 {
        s.remote
            .notify(&proto::encode_plist(0, attached(id, "FLOOD")));
    }
    s.daemon.wait_devices(1 + 128);
    // Losing framing drops the remote and nothing else.
    s.remote.notify(&[0xff; 64]);
    s.daemon.wait_devices(1);
    assert!(s.daemon.ctl(&["add", &address]).status.success());
    s.daemon.wait_devices(2);
}

#[test]
fn socket_is_replaced_and_restored() {
    let dir = TempDir::new();
    let (socket, moved) = (dir.join("usbmuxd"), dir.join("usbmuxd.orig"));
    let _mock = Mock::unix("LOCAL-UDID", &socket);
    let direct = |path: &Path| {
        let mut client = Client::try_connect(path)?;
        let reply = client.request(proto::request("ReadBUID"));
        proto::get_str(&reply, "From").map(str::to_owned)
    };

    // Refuses to take over a socket without being told to.
    let mut daemon = Daemon::spawn(&socket, &["-n", "-l", moved.to_str().unwrap()]);
    assert!(!daemon.child.wait().unwrap().success());
    assert!(direct(&socket).is_some() && !moved.exists());

    for signal in [libc::SIGTERM, libc::SIGINT, libc::SIGHUP] {
        let mut daemon = Daemon::spawn(&socket, &["-R"]);
        eventually(|| moved.exists().then_some(()));
        daemon.wait_devices(1);
        assert!(direct(&moved).is_some());
        // A second instance must not disturb the first.
        let mut second = Daemon::spawn(&socket, &["-R"]);
        assert!(!second.child.wait().unwrap().success());
        daemon.wait_devices(1);
        assert!(daemon.signal(signal).success());
        assert!(!moved.exists());
        assert!(direct(&socket).is_some());
    }

    // A killed daemon leaves the socket moved; the next one picks it up.
    let mut daemon = Daemon::spawn(&socket, &["-R"]);
    daemon.wait_devices(1);
    daemon.signal(libc::SIGKILL);
    assert!(moved.exists() && UnixStream::connect(&socket).is_err());
    let mut daemon = Daemon::spawn(&socket, &["-R"]);
    daemon.wait_devices(1);
    daemon.signal(libc::SIGKILL);

    // Or it can be put back without running the daemon.
    let mut restore = Daemon::spawn(&socket, &["--restore"]);
    assert!(restore.child.wait().unwrap().success());
    assert!(!moved.exists() && direct(&socket).is_some());

    // If something else took over the path, it is left alone.
    let mut daemon = Daemon::spawn(&socket, &["-R"]);
    daemon.wait_devices(1);
    std::fs::remove_file(&socket).unwrap();
    let _other = Mock::unix("OTHER", &socket);
    daemon.signal(libc::SIGTERM);
    assert_eq!(direct(&socket).as_deref(), Some("OTHER"));
    assert_eq!(direct(&moved).as_deref(), Some("LOCAL-UDID"));
}

#[test]
fn files_that_are_not_sockets_are_never_touched() {
    let dir = TempDir::new();
    let (socket, moved) = (dir.join("usbmuxd"), dir.join("usbmuxd.orig"));
    std::fs::write(&socket, "precious").unwrap();
    for args in [&["-n"][..], &["-n", "-R"]] {
        let mut daemon = Daemon::spawn(&socket, args);
        assert!(!daemon.child.wait().unwrap().success());
    }
    std::fs::remove_file(&socket).unwrap();
    std::fs::write(&moved, "precious").unwrap();
    let _mock = Mock::unix("LOCAL-UDID", &socket);
    let mut daemon = Daemon::spawn(&socket, &["-R"]);
    assert!(!daemon.child.wait().unwrap().success());
    assert_eq!(std::fs::read_to_string(&moved).unwrap(), "precious");
}

#[test]
fn background_daemon_reports_startup_and_stops_cleanly() {
    let dir = TempDir::new();
    let (socket, local) = (dir.join("mux"), dir.join("local"));
    let run = || {
        Command::new(env!("CARGO_BIN_EXE_mor-usbfluxd"))
            .args([
                "-m",
                "-s",
                socket.to_str().unwrap(),
                "-l",
                local.to_str().unwrap(),
            ])
            .output()
            .unwrap()
    };
    let failed = run();
    assert_eq!(failed.status.code(), Some(1));
    assert!(String::from_utf8_lossy(&failed.stderr).contains("no usbmuxd is available"));

    let _mock = Mock::unix("LOCAL-UDID", &local);
    assert!(run().status.success());
    // The socket is ready as soon as the command returns.
    let stream = UnixStream::connect(&socket).unwrap();
    let mut pid: libc::pid_t = 0;
    let mut len = size_of::<libc::pid_t>() as libc::socklen_t;
    // SAFETY: LOCAL_PEERPID writes a pid_t into the given buffer.
    let status = unsafe {
        libc::getsockopt(
            std::os::fd::AsRawFd::as_raw_fd(&stream),
            libc::SOL_LOCAL,
            libc::LOCAL_PEERPID,
            (&raw mut pid).cast(),
            &mut len,
        )
    };
    assert!(status == 0 && pid > 1);
    // SAFETY: signals the daemon started above.
    unsafe { libc::kill(pid, libc::SIGTERM) };
    eventually(|| (!socket.exists()).then_some(()));
}
