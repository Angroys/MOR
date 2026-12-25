// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Port of usbfluxctl: manages the instances of a running mor-usbfluxd.

use mor_usbfluxd::proto::{self, Packet};
use mor_usbfluxd::{SYSTEM_SOCKET, address};
use plist::{Dictionary, Value};
use std::io::{Read, Write};
use std::os::unix::net::UnixStream;
use std::process::ExitCode;
use std::time::{Duration, Instant};

const USAGE: &str = "\
usage: mor-usbfluxctl [--socket PATH] COMMAND
  add HOSTADDR[:PORT]   connect to a remote usbmuxd
  del HOSTADDR[:PORT]   disconnect from a remote usbmuxd
  list [xml]            show instances and their devices
  devices [xml]         show attached devices (works with any usbmuxd)
  listeners             show clients listening for devices, as XML
";
/// Large enough for the longest reply the daemon will send.
const MAX_REPLY: usize = 0x80_0000;
const TIMEOUT: Duration = Duration::from_secs(30);

fn query(socket: &str, request: Dictionary) -> Result<Dictionary, String> {
    let mut stream = UnixStream::connect(socket)
        .map_err(|e| format!("Failed to connect to usbmuxd socket {socket}: {e}"))?;
    let failed = |e: std::io::Error| format!("Failed to communicate with {socket}: {e}");
    stream
        .write_all(&proto::encode_plist(0, request))
        .map_err(failed)?;
    let deadline = Instant::now() + TIMEOUT;
    let mut buf = Vec::new();
    let mut chunk = [0; 8192];
    let packet: Packet = loop {
        if let Some(packet) = proto::take_packet(&mut buf, MAX_REPLY).map_err(|e| e.to_string())? {
            break packet;
        }
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return Err("Timed out waiting for a reply".into());
        }
        stream.set_read_timeout(Some(left)).map_err(failed)?;
        match stream.read(&mut chunk).map_err(failed)? {
            0 => return Err("Connection closed before a full reply was received".into()),
            n => buf.extend_from_slice(&chunk[..n]),
        }
    };
    if packet.message != proto::MSG_PLIST {
        return Err(format!(
            "Unexpected message type {} received",
            packet.message
        ));
    }
    proto::parse_plist(&packet.payload).ok_or_else(|| "Failed to parse plist from response".into())
}

/// Text from a remote must not be able to send terminal control sequences.
fn clean(text: &str) -> String {
    text.chars()
        .map(|c| if c.is_control() { '?' } else { c })
        .collect()
}

fn print_xml(dict: Dictionary) -> Result<(), String> {
    let mut xml = Vec::new();
    Value::Dictionary(dict)
        .to_writer_xml(&mut xml)
        .map_err(|e| e.to_string())?;
    println!("{}", String::from_utf8_lossy(&xml));
    Ok(())
}

fn list(socket: &str, xml: bool) -> Result<(), String> {
    let reply = query(socket, proto::message("Instances"))?;
    let Some(instances) = reply.get("Instances").and_then(Value::as_dictionary) else {
        return Err(
            "Failed to get list of instances. Make sure that mor-usbfluxd is running.".into(),
        );
    };
    if xml {
        return print_xml(reply);
    }
    for (id, instance) in instances {
        let Some(instance) = instance.as_dictionary() else {
            continue;
        };
        let name = if instance.get("IsUnix").and_then(Value::as_boolean) == Some(true) {
            "Local".to_owned()
        } else {
            let host = proto::get_str(instance, "Host").unwrap_or("?");
            format!(
                "{}:{}",
                clean(host),
                proto::get_u16(instance, "Port").unwrap_or(0)
            )
        };
        let devices = instance.get("Devices").and_then(Value::as_array);
        println!("{}: {name} ({})", clean(id), devices.map_or(0, Vec::len));
        for device in devices.into_iter().flatten().filter_map(Value::as_string) {
            println!("\t{}", clean(device));
        }
    }
    Ok(())
}

fn devices(socket: &str, xml: bool) -> Result<(), String> {
    let reply = query(socket, proto::message("ListDevices"))?;
    let Some(devices) = reply.get("DeviceList").and_then(Value::as_array) else {
        return Err("Failed to get list of devices.".into());
    };
    if xml {
        return print_xml(reply);
    }
    for device in devices.iter().filter_map(Value::as_dictionary) {
        let id = proto::get_u32(device, "DeviceID").unwrap_or(0);
        println!(
            "{id:#010x}\t{}",
            clean(proto::serial(device).unwrap_or("?"))
        );
    }
    Ok(())
}

/// Sends AddInstance or RemoveInstance; returns the daemon's result code.
fn change(socket: &str, kind: &str, target: &str) -> Result<u32, String> {
    let (host, port) = address::parse(target)?;
    let mut request = proto::message(kind);
    request.insert("HostAddress".into(), Value::from(host));
    request.insert("PortNumber".into(), Value::from(u64::from(port)));
    let reply = query(socket, request)?;
    proto::get_u32(&reply, "Number").ok_or_else(|| "Unexpected reply received".into())
}

fn report(action: &str, code: u32) -> ExitCode {
    let reason = match (action, code) {
        (_, 0) => {
            println!("SUCCESS");
            return ExitCode::SUCCESS;
        }
        (_, 1) => "Make sure that mor-usbfluxd is running.".to_owned(),
        ("add", 2) => "Remote is already present.".to_owned(),
        ("add", 3) | ("remove", 2) => {
            "Make sure the remote address and/or port is correct.".to_owned()
        }
        _ => format!("Error code {code}"),
    };
    eprintln!("Failed to {action} remote instance. {reason}");
    ExitCode::from(u8::try_from(code).unwrap_or(u8::MAX))
}

fn main() -> ExitCode {
    let mut args: Vec<String> = std::env::args_os()
        .skip(1)
        .map(|a| a.to_string_lossy().into_owned())
        .collect();
    let mut socket = SYSTEM_SOCKET.to_owned();
    if args.len() >= 2 && matches!(args[0].as_str(), "-s" | "--socket") {
        socket = args.remove(1);
        args.remove(0);
    }
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let done = |result: Result<(), String>| result.map(|()| ExitCode::SUCCESS);
    let result = match args[..] {
        ["add", target] => change(&socket, "AddInstance", target).map(|c| report("add", c)),
        ["del", target] => change(&socket, "RemoveInstance", target).map(|c| report("remove", c)),
        ["list"] => done(list(&socket, false)),
        ["list", "xml"] => done(list(&socket, true)),
        ["devices"] => done(devices(&socket, false)),
        ["devices", "xml"] => done(devices(&socket, true)),
        ["listeners"] => done(query(&socket, proto::message("ListListeners")).and_then(print_xml)),
        ["-h" | "--help"] => {
            print!("{USAGE}");
            return ExitCode::SUCCESS;
        }
        _ => {
            eprint!("{USAGE}");
            return ExitCode::from(2);
        }
    };
    result.unwrap_or_else(|e| {
        eprintln!("{e}");
        ExitCode::FAILURE
    })
}
