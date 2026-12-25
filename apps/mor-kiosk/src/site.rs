//! Keeps the kiosk on one site.

#[derive(Debug, PartialEq, Eq)]
pub struct Origin<'a> {
    pub scheme: &'a str,
    host: &'a str,
    port: Option<&'a str>,
}

pub fn origin(url: &str) -> Option<Origin<'_>> {
    let (scheme, rest) = url.split_once("://")?;
    let authority = rest.split(['/', '?', '#', '\\']).next()?;
    let host_port = authority.rsplit('@').next()?;
    let (host, port) = match host_port.rsplit_once(':') {
        // A colon inside [...] belongs to an IPv6 address.
        Some((h, p)) if !p.contains(']') => (h, Some(p)),
        _ => (host_port, None),
    };
    let default = if scheme.eq_ignore_ascii_case("https") { "443" } else { "80" };
    (!host.is_empty()).then_some(Origin { scheme, host, port: port.filter(|p| !p.is_empty() && *p != default) })
}

pub fn same_site(a: &str, b: &str) -> bool {
    match (origin(a), origin(b)) {
        (Some(a), Some(b)) => {
            a.scheme.eq_ignore_ascii_case(b.scheme) && a.host.eq_ignore_ascii_case(b.host) && a.port == b.port
        }
        _ => false,
    }
}

#[cfg(test)]
mod tests {
    use super::same_site;

    #[test]
    fn sites() {
        let home = "http://kiosk.test:4173/";
        assert!(same_site(home, "http://KIOSK.test:4173/page?x#y"));
        assert!(same_site("http://a.test", "http://a.test:80/x"));
        assert!(same_site("http://[::1]:80/", "http://[::1]/x"));
        for other in [
            "http://kiosk.test/", "https://kiosk.test:4173/", "http://kiosk.test:41730/", "http://kiosk.test:4173@evil.test/",
            "http://evil.test/http://kiosk.test:4173/", "about:blank", "",
        ] {
            assert!(!same_site(home, other), "{other}");
        }
    }
}
