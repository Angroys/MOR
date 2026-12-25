//! Title clean-up: strips anything that looks like a key and shortens to a fixed length.

const TASK_MAX: usize = 48;

/// Length in bytes of the secret at the start of `s`, if there is one.
fn secret_len(s: &str) -> Option<usize> {
    let run = |prefix: usize, underscore: bool, dash: bool| {
        let n = s.as_bytes()[prefix..]
            .iter()
            .take_while(|&&b| b.is_ascii_alphanumeric() || (underscore && b == b'_') || (dash && b == b'-'))
            .count();
        (n >= 8).then_some(prefix + n)
    };
    let b = s.as_bytes();
    if s.starts_with("sk-") {
        run(3, true, true)
    } else if s.starts_with("github_pat_") {
        run(11, true, false)
    } else if b.len() > 4 && s.starts_with("gh") && b"pousr".contains(&b[2]) && b[3] == b'_' {
        run(4, true, false)
    } else if s.starts_with("AIza") {
        run(4, true, true)
    } else if b.len() > 5 && s.starts_with("xox") && b"baprs".contains(&b[3]) && b[4] == b'-' {
        run(5, false, true)
    } else {
        None
    }
}

fn strip_secrets(raw: &str) -> String {
    let mut out = String::with_capacity(raw.len());
    let mut rest = raw;
    while let Some(c) = rest.chars().next() {
        let skip = secret_len(rest).unwrap_or_else(|| {
            out.push(c);
            c.len_utf8()
        });
        rest = &rest[skip..];
    }
    out
}

pub fn clean_title(raw: &str) -> String {
    let stripped = strip_secrets(raw);
    let words: Vec<&str> = stripped
        .split(|c: char| c <= '\x1f' || c == '\u{feff}' || (c.is_whitespace() && c != '\u{85}'))
        .filter(|w| !w.is_empty())
        .collect();
    let text = words.join(" ");
    // Lengths are counted in UTF-16 units, as JavaScript does.
    let units: Vec<u16> = text.encode_utf16().collect();
    if units.len() <= TASK_MAX {
        return text;
    }
    let mut cut = &units[..TASK_MAX - 1];
    if let Some(space) = cut.iter().rposition(|&u| u == u16::from(b' '))
        && space > TASK_MAX / 2
    {
        cut = &cut[..space];
    }
    // Never leave half of a surrogate pair at the end.
    if cut.last().is_some_and(|u| (0xd800..0xdc00).contains(u)) {
        cut = &cut[..cut.len() - 1];
    }
    let cut = String::from_utf16_lossy(cut);
    format!("{}…", cut.trim_end_matches([',', '.', ';', ':', '!', '?', '-']))
}

/// JavaScript's `encodeURIComponent`.
pub fn encode_uri_component(s: &str) -> String {
    let mut out = String::new();
    for b in s.bytes() {
        if b.is_ascii_alphanumeric() || b"-_.!~*'()".contains(&b) {
            out.push(b as char);
        } else {
            out.push_str(&format!("%{b:02X}"));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn secrets_are_removed() {
        for key in ["sk-abcd_efgh-1", "ghp_abcdefgh1", "github_pat_abcdefgh1", "AIzaabcdefgh", "xoxb-1234-5678"] {
            assert_eq!(clean_title(&format!("fix {key} now")), "fix now", "{key}");
        }
        assert_eq!(clean_title("sk-short"), "sk-short");
        assert_eq!(clean_title("xox"), "xox");
        assert_eq!(clean_title("ghp_é"), "ghp_é");
    }

    #[test]
    fn whitespace_and_length() {
        assert_eq!(clean_title("  a\n\t b\u{a0}c "), "a b c");
        assert_eq!(clean_title(" \n"), "");
        assert_eq!(clean_title(&"x".repeat(48)), "x".repeat(48));
        assert_eq!(clean_title(&"x".repeat(49)), format!("{}…", "x".repeat(47)));
        let long = format!("{}, {}", "a".repeat(30), "b".repeat(30));
        assert_eq!(clean_title(&long), format!("{}…", "a".repeat(30)));
        let emoji = format!("{}\u{1f600}tail", "x".repeat(46));
        assert_eq!(clean_title(&emoji), format!("{}…", "x".repeat(46)));
    }

    #[test]
    fn uri() {
        assert_eq!(encode_uri_component("mac mini/é"), "mac%20mini%2F%C3%A9");
    }
}
