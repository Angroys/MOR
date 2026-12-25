// SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only
//! Parsing of `HOST[:PORT]` remote addresses.

pub const DEFAULT_PORT: u16 = 5000;
pub const MAX_HOST_LEN: usize = 255;

/// Accepts `host`, `host:port`, `v6addr` and `[v6addr]:port`.
pub fn parse(text: &str) -> Result<(String, u16), String> {
    let (host, port) = if let Some(rest) = text.strip_prefix('[') {
        let (host, tail) = rest
            .split_once(']')
            .ok_or_else(|| format!("missing ']' in {text:?}"))?;
        match tail.strip_prefix(':') {
            Some(port) => (host, Some(port)),
            None if tail.is_empty() => (host, None),
            None => return Err(format!("unexpected text after ']' in {text:?}")),
        }
    } else if text.parse::<std::net::Ipv6Addr>().is_ok() {
        (text, None)
    } else {
        match text.split_once(':') {
            Some((host, port)) => (host, Some(port)),
            None => (text, None),
        }
    };
    if !valid_host(host) {
        return Err(format!("invalid host in {text:?}"));
    }
    let port = match port {
        None => DEFAULT_PORT,
        Some(p) => match p.parse::<u16>() {
            Ok(n) if n != 0 => n,
            _ => return Err(format!("invalid port in {text:?}")),
        },
    };
    Ok((host.to_owned(), port))
}

pub fn valid_host(host: &str) -> bool {
    !host.is_empty()
        && host.len() <= MAX_HOST_LEN
        && !host.chars().any(|c| c.is_control() || c.is_whitespace())
}

#[cfg(test)]
mod tests {
    use super::parse;

    #[test]
    fn accepts_valid_addresses() {
        assert_eq!(parse("box").unwrap(), ("box".into(), 5000));
        assert_eq!(parse("192.0.2.2:5001").unwrap(), ("192.0.2.2".into(), 5001));
        assert_eq!(parse("[::1]:7").unwrap(), ("::1".into(), 7));
        assert_eq!(parse("[::1]").unwrap(), ("::1".into(), 5000));
        assert_eq!(parse("fe80::1").unwrap(), ("fe80::1".into(), 5000));
    }

    #[test]
    fn rejects_invalid_addresses() {
        for bad in [
            "", ":1", "a:", "a:0", "a:65536", "a:x", "[::1", "[::1]x", "a b",
        ] {
            assert!(parse(bad).is_err(), "{bad:?}");
        }
        assert!(parse(&"a".repeat(256)).is_err());
    }
}
