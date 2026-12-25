// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//
// Derived from usbfluxd's usbmuxd-proto.h, client.c and usbmux_remote.c:
// Copyright (C) 2009 Paul Sladen, Nikias Bassen, Hector Martin
// Copyright (C) 2018 Nikias Bassen
//! The usbmuxd wire protocol. Everything here treats its input as hostile.

use plist::{Dictionary, Value};

pub const HEADER_LEN: usize = 16;
/// Longest message accepted from a client.
pub const MAX_CLIENT_MESSAGE: usize = 0x10000;
/// Longest message accepted from a usbmuxd instance.
pub const MAX_MUX_MESSAGE: usize = 0x80000;

pub const MSG_RESULT: u32 = 1;
pub const MSG_CONNECT: u32 = 2;
pub const MSG_LISTEN: u32 = 3;
pub const MSG_DEVICE_ADD: u32 = 4;
pub const MSG_DEVICE_REMOVE: u32 = 5;
pub const MSG_PLIST: u32 = 8;

pub const RESULT_OK: u32 = 0;
pub const RESULT_BADCOMMAND: u32 = 1;
pub const RESULT_BADDEV: u32 = 2;
pub const RESULT_CONNREFUSED: u32 = 3;
pub const RESULT_BADVERSION: u32 = 6;

const SERIAL_LEN: usize = 256;
const DEVICE_RECORD_LEN: usize = 4 + 2 + SERIAL_LEN + 2 + 4;

#[derive(Debug, Clone, PartialEq)]
pub struct Packet {
    pub version: u32,
    pub message: u32,
    pub tag: u32,
    pub payload: Vec<u8>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ProtoError {
    TooShort(u32),
    TooLong(u32),
}

impl std::fmt::Display for ProtoError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::TooShort(n) => write!(f, "message is too short ({n} bytes)"),
            Self::TooLong(n) => write!(f, "message is too long ({n} bytes)"),
        }
    }
}

pub fn u32_at(data: &[u8], offset: usize) -> Option<u32> {
    let bytes = data.get(offset..offset.checked_add(4)?)?;
    Some(u32::from_le_bytes(bytes.try_into().ok()?))
}

fn u16_at(data: &[u8], offset: usize) -> Option<u16> {
    let bytes = data.get(offset..offset.checked_add(2)?)?;
    Some(u16::from_le_bytes(bytes.try_into().ok()?))
}

/// Removes and returns the first complete packet of `buf`, or `None` if more
/// data is needed. The claimed length is checked before anything is stored.
pub fn take_packet(buf: &mut Vec<u8>, max: usize) -> Result<Option<Packet>, ProtoError> {
    let (Some(length), Some(version), Some(message), Some(tag)) = (
        u32_at(buf, 0),
        u32_at(buf, 4),
        u32_at(buf, 8),
        u32_at(buf, 12),
    ) else {
        return Ok(None);
    };
    let len = length as usize;
    if len < HEADER_LEN {
        return Err(ProtoError::TooShort(length));
    }
    if len > max {
        return Err(ProtoError::TooLong(length));
    }
    let Some(payload) = buf.get(HEADER_LEN..len) else {
        return Ok(None);
    };
    let packet = Packet {
        version,
        message,
        tag,
        payload: payload.to_vec(),
    };
    buf.drain(..len);
    Ok(Some(packet))
}

pub fn encode(version: u32, message: u32, tag: u32, payload: &[u8]) -> Vec<u8> {
    let length = u32::try_from(HEADER_LEN + payload.len()).expect("outgoing message under 4 GiB");
    let mut out = Vec::with_capacity(HEADER_LEN + payload.len());
    for field in [length, version, message, tag] {
        out.extend_from_slice(&field.to_le_bytes());
    }
    out.extend_from_slice(payload);
    out
}

pub fn encode_plist(tag: u32, dict: Dictionary) -> Vec<u8> {
    let mut xml = Vec::new();
    if let Err(e) = Value::Dictionary(dict).to_writer_xml(&mut xml) {
        // Only possible for values XML cannot express; send an empty reply.
        crate::log!(ERROR, "could not serialize plist: {e}");
        xml.clear();
    }
    encode(1, MSG_PLIST, tag, &xml)
}

pub fn encode_result(proto: u32, tag: u32, result: u32) -> Vec<u8> {
    if proto == 1 {
        let mut dict = message("Result");
        dict.insert("Number".into(), Value::from(u64::from(result)));
        encode_plist(tag, dict)
    } else {
        encode(proto, MSG_RESULT, tag, &result.to_le_bytes())
    }
}

/// Parses an XML plist whose root is a dictionary. The plist crate limits its
/// nesting depth and does not expand entities declared in the document.
pub fn parse_plist(payload: &[u8]) -> Option<Dictionary> {
    // libusbmuxd implementations may include a trailing NUL.
    let end = payload.iter().rposition(|b| *b != 0).map_or(0, |i| i + 1);
    Value::from_reader_xml(payload.get(..end)?)
        .ok()?
        .into_dictionary()
}

/// A plist message carrying only its type.
pub fn message(kind: &str) -> Dictionary {
    let mut dict = Dictionary::new();
    dict.insert("MessageType".into(), Value::from(kind));
    dict
}

/// A request identifying this program to another usbmuxd.
pub fn request(kind: &str) -> Dictionary {
    let mut dict = message(kind);
    dict.insert("BundleID".into(), Value::from("io.github.mor.usbfluxd"));
    dict.insert(
        "ClientVersionString".into(),
        Value::from(concat!("mor-usbfluxd ", env!("CARGO_PKG_VERSION"))),
    );
    dict.insert("ProgName".into(), Value::from("mor-usbfluxd"));
    dict.insert("kLibUSBMuxVersion".into(), Value::from(3u64));
    dict
}

pub fn get_str<'a>(dict: &'a Dictionary, key: &str) -> Option<&'a str> {
    dict.get(key)?.as_string()
}

pub fn get_u32(dict: &Dictionary, key: &str) -> Option<u32> {
    u32::try_from(dict.get(key)?.as_unsigned_integer()?).ok()
}

pub fn get_u16(dict: &Dictionary, key: &str) -> Option<u16> {
    u16::try_from(dict.get(key)?.as_unsigned_integer()?).ok()
}

pub fn serial(device: &Dictionary) -> Option<&str> {
    get_str(device.get("Properties")?.as_dictionary()?, "SerialNumber")
}

/// The result code in a reply, or `None` if the packet is not a valid result.
pub fn result_of(packet: &Packet) -> Option<u32> {
    match packet.message {
        MSG_RESULT => u32_at(&packet.payload, 0),
        MSG_PLIST => {
            let dict = parse_plist(&packet.payload)?;
            (get_str(&dict, "MessageType")? == "Result").then(|| get_u32(&dict, "Number"))?
        }
        _ => None,
    }
}

/// Converts the payload of a binary connect request to its plist form. The
/// port stays in network byte order, as in the plist protocol.
pub fn decode_connect(payload: &[u8]) -> Option<Dictionary> {
    let mut dict = message("Connect");
    dict.insert(
        "DeviceID".into(),
        Value::from(u64::from(u32_at(payload, 0)?)),
    );
    dict.insert(
        "PortNumber".into(),
        Value::from(u64::from(u16_at(payload, 4)?)),
    );
    Some(dict)
}

#[derive(Debug, PartialEq)]
pub enum DeviceEvent {
    Attached(u32, Dictionary),
    Detached(u32),
}

/// Interprets a message sent by usbmuxd to a listener.
pub fn device_event(packet: &Packet) -> Option<DeviceEvent> {
    match packet.message {
        MSG_DEVICE_ADD => decode_device_record(&packet.payload),
        MSG_DEVICE_REMOVE => u32_at(&packet.payload, 0).map(DeviceEvent::Detached),
        MSG_PLIST => {
            let dict = parse_plist(&packet.payload)?;
            let id = get_u32(&dict, "DeviceID")?;
            match get_str(&dict, "MessageType")? {
                "Attached" => Some(DeviceEvent::Attached(id, dict)),
                "Detached" => Some(DeviceEvent::Detached(id)),
                _ => None,
            }
        }
        _ => None,
    }
}

fn decode_device_record(data: &[u8]) -> Option<DeviceEvent> {
    let id = u32_at(data, 0)?;
    let product = u16_at(data, 4)?;
    let serial = data.get(6..6 + SERIAL_LEN)?;
    let location = u32_at(data, 6 + SERIAL_LEN + 2)?;
    let end = serial.iter().position(|b| *b == 0).unwrap_or(SERIAL_LEN);
    // Control characters would make the XML sent to clients invalid.
    let serial: String = String::from_utf8_lossy(&serial[..end])
        .chars()
        .filter(|c| !c.is_control())
        .collect();

    let mut props = Dictionary::new();
    props.insert("ConnectionType".into(), Value::from("USB"));
    props.insert("DeviceID".into(), Value::from(u64::from(id)));
    props.insert("LocationID".into(), Value::from(u64::from(location)));
    props.insert("ProductID".into(), Value::from(u64::from(product)));
    props.insert("SerialNumber".into(), Value::from(serial));
    let mut dict = message("Attached");
    dict.insert("DeviceID".into(), Value::from(u64::from(id)));
    dict.insert("Properties".into(), Value::Dictionary(props));
    Some(DeviceEvent::Attached(id, dict))
}

pub fn encode_attached(proto: u32, id: u32, device: &Dictionary) -> Vec<u8> {
    if proto == 1 {
        return encode_plist(0, device.clone());
    }
    let props = device.get("Properties").and_then(Value::as_dictionary);
    // The binary record has fixed-width fields, so wide values are truncated.
    let number = |key| {
        props
            .and_then(|p| p.get(key))
            .and_then(Value::as_unsigned_integer)
            .unwrap_or(0)
    };
    let serial = serial(device).unwrap_or("").as_bytes();
    let serial = &serial[..serial.len().min(SERIAL_LEN - 1)];
    let mut record = Vec::with_capacity(DEVICE_RECORD_LEN);
    record.extend_from_slice(&id.to_le_bytes());
    record.extend_from_slice(&(number("ProductID") as u16).to_le_bytes());
    record.extend_from_slice(serial);
    record.resize(6 + SERIAL_LEN + 2, 0);
    record.extend_from_slice(&(number("LocationID") as u32).to_le_bytes());
    encode(0, MSG_DEVICE_ADD, 0, &record)
}

pub fn encode_detached(proto: u32, id: u32) -> Vec<u8> {
    if proto == 1 {
        let mut dict = message("Detached");
        dict.insert("DeviceID".into(), Value::from(u64::from(id)));
        encode_plist(0, dict)
    } else {
        encode(0, MSG_DEVICE_REMOVE, 0, &id.to_le_bytes())
    }
}

/// Device IDs seen by clients: the remote's ID in the top byte, the ID given
/// by that remote's usbmuxd in the rest. Remote 0 is the local usbmuxd.
/// IDs that need more than 24 bits cannot be mapped without ambiguity.
pub fn map_id(remote: u8, id: u32) -> Option<u32> {
    (id <= 0x00FF_FFFF).then_some(u32::from(remote) << 24 | id)
}

pub fn split_id(id: u32) -> (u8, u32) {
    ((id >> 24) as u8, id & 0x00FF_FFFF)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn packets_round_trip_and_wait_for_data() {
        let whole = encode(1, MSG_PLIST, 7, b"hello");
        for cut in 0..whole.len() {
            let mut buf = whole[..cut].to_vec();
            assert_eq!(take_packet(&mut buf, 100), Ok(None));
            assert_eq!(buf.len(), cut);
        }
        let mut buf = [whole.as_slice(), b"rest"].concat();
        let packet = take_packet(&mut buf, 100).unwrap().unwrap();
        assert_eq!((packet.version, packet.message, packet.tag), (1, 8, 7));
        assert_eq!(packet.payload, b"hello");
        assert_eq!(buf, b"rest");
    }

    #[test]
    fn bad_lengths_are_rejected_from_the_header_alone() {
        for (length, expected) in [
            (0, ProtoError::TooShort(0)),
            (15, ProtoError::TooShort(15)),
            (101, ProtoError::TooLong(101)),
            (u32::MAX, ProtoError::TooLong(u32::MAX)),
        ] {
            let mut buf = encode(1, 8, 0, b"");
            buf[..4].copy_from_slice(&u32::to_le_bytes(length));
            assert_eq!(take_packet(&mut buf, 100), Err(expected));
        }
        let mut buf = encode(1, 8, 0, &[0; 84]);
        assert!(take_packet(&mut buf, 100).unwrap().is_some());
    }

    #[test]
    fn malformed_plists_are_rejected() {
        for bad in [
            &b""[..],
            b"\0\0\0",
            b"garbage",
            b"<plist>",
            b"<plist version=\"1.0\"><dict><key>a</key></dict></plist>",
            b"<plist version=\"1.0\"><array/></plist>",
            b"<plist version=\"1.0\"><string>x</string></plist>",
            b"<plist version=\"1.0\"><dict><key>a</key><integer>zz</integer></dict></plist>",
            b"\xff\xfe<\0p\0",
            b"bplist00\xd0\x08\0\0\0\0\0\0\x01\x01\0\0\0\0\0\0\0\x01\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\x09",
        ] {
            assert_eq!(parse_plist(bad), None, "{:?}", String::from_utf8_lossy(bad));
        }
    }

    #[test]
    fn deeply_nested_plist_is_rejected() {
        let n = 30_000;
        let xml = format!(
            "<plist version=\"1.0\"><dict><key>a</key>{}{}</dict></plist>",
            "<array>".repeat(n),
            "</array>".repeat(n)
        );
        assert_eq!(parse_plist(xml.as_bytes()), None);
    }

    #[test]
    fn declared_entities_are_not_expanded() {
        let xml = b"<!DOCTYPE p [<!ENTITY a \"boom\">]>\
            <plist><dict><key>k</key><string>x&a;y&lt;</string></dict></plist>";
        assert_eq!(get_str(&parse_plist(xml).unwrap(), "k"), Some("xy<"));
    }

    #[test]
    fn wrong_types_and_ranges_yield_none() {
        let mut dict = message("Attached");
        dict.insert("DeviceID".into(), Value::from("1"));
        let bytes = encode_plist(0, dict.clone())[HEADER_LEN..].to_vec();
        let packet = |payload| Packet {
            version: 1,
            message: MSG_PLIST,
            tag: 0,
            payload,
        };
        assert_eq!(device_event(&packet(bytes)), None);
        dict.insert("DeviceID".into(), Value::from(u64::MAX));
        assert_eq!(get_u32(&dict, "DeviceID"), None);
        dict.insert("DeviceID".into(), Value::from(-1i64));
        assert_eq!(get_u32(&dict, "DeviceID"), None);
        assert_eq!(result_of(&packet(b"junk".to_vec())), None);
    }

    #[test]
    fn truncated_binary_payloads_yield_none() {
        for message in 0..10 {
            for len in 0..DEVICE_RECORD_LEN {
                let packet = Packet {
                    version: 0,
                    message,
                    tag: 0,
                    payload: vec![0xff; len],
                };
                let event = device_event(&packet);
                assert_eq!(event.is_some(), message == MSG_DEVICE_REMOVE && len >= 4);
                assert_eq!(
                    result_of(&packet).is_some(),
                    message == MSG_RESULT && len >= 4
                );
                assert_eq!(decode_connect(&packet.payload).is_some(), len >= 6);
            }
        }
    }

    #[test]
    fn binary_device_record_round_trips() {
        let mut data = vec![0u8; DEVICE_RECORD_LEN];
        data[0] = 5;
        data[4..6].copy_from_slice(&0x12a8u16.to_le_bytes());
        data[6..10].copy_from_slice(b"UDID");
        data[264..].copy_from_slice(&99u32.to_le_bytes());
        let Some(DeviceEvent::Attached(5, dict)) = decode_device_record(&data) else {
            panic!("not decoded");
        };
        assert_eq!(serial(&dict), Some("UDID"));
        assert_eq!(&encode_attached(0, 5, &dict)[HEADER_LEN..], &data[..]);
        // A serial without terminator, and one too long for the record.
        data[6..262].fill(b'x');
        let Some(DeviceEvent::Attached(_, dict)) = decode_device_record(&data) else {
            panic!("not decoded");
        };
        assert_eq!(
            encode_attached(0, 5, &dict).len(),
            HEADER_LEN + DEVICE_RECORD_LEN
        );
    }

    #[test]
    fn random_bytes_never_panic() {
        let mut state = 0x9e37_79b9_7f4a_7c15u64;
        let mut next = move || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state
        };
        let seed = encode_plist(1, request("Listen"));
        for _ in 0..20_000 {
            let mut buf = seed.clone();
            for _ in 0..next() % 8 {
                let at = next() as usize % buf.len();
                buf[at] = next() as u8;
            }
            buf.truncate(next() as usize % (seed.len() * 2));
            while let Ok(Some(packet)) = take_packet(&mut buf, MAX_CLIENT_MESSAGE) {
                let _ = (
                    device_event(&packet),
                    result_of(&packet),
                    decode_connect(&packet.payload),
                );
            }
        }
    }

    #[test]
    fn device_ids_are_mapped_and_split() {
        assert_eq!(map_id(0, 3), Some(3));
        assert_eq!(map_id(255, 0xFF_FFFF), Some(u32::MAX));
        assert_eq!(map_id(2, 0x0100_0001), None);
        assert_eq!(split_id(0x0200_0003), (2, 3));
    }
}
