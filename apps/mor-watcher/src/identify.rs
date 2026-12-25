//! Decides which agent a command line belongs to. Only the agent, provider and model names ever
//! leave this module; arguments, URLs and environment values are never forwarded.

const IGNORED: [&str; 6] = [
    "CursorUIViewService",
    "chrome_crashpad_handler",
    "chrome-native-host",
    "Claude Helper",
    "bg-pty-host",
    "bg-spare",
];

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Agent {
    pub agent: &'static str,
    pub provider: Option<&'static str>,
    pub model: Option<String>,
    pub remote: bool,
}

/// Node's `path.basename` for POSIX paths.
pub fn basename(path: &str) -> &str {
    let path = path.trim_end_matches('/');
    path.rsplit('/').next().unwrap_or("")
}

fn known(name: &str) -> Option<&'static str> {
    Some(match name {
        "claude" => "Claude",
        "codex" => "Codex",
        "opencode" => "OpenCode",
        "gemini" | "agy" | "antigravity" => "Gemini",
        "cursor" => "Cursor",
        _ => return None,
    })
}

fn is_runtime(name: &str) -> bool {
    matches!(name, "node" | "nodejs" | "bun" | "bash" | "sh")
        || name.strip_prefix("python").is_some_and(|v| v.chars().all(|c| c.is_ascii_digit() || c == '.'))
}

fn starts_with_ci(s: &str, prefix: &str) -> bool {
    s.get(..prefix.len()).is_some_and(|p| p.eq_ignore_ascii_case(prefix))
}

fn ends_with_ci(s: &str, suffix: &str) -> bool {
    s.len() >= suffix.len() && s.as_bytes()[s.len() - suffix.len()..].eq_ignore_ascii_case(suffix.as_bytes())
}

/// Everything after these is prompt text, not options.
fn starts_prompt(arg: &str) -> bool {
    ["--prompt", "-p", "--message", "--query", "--"]
        .iter()
        .any(|p| arg.strip_prefix(p).is_some_and(|rest| rest.is_empty() || rest.starts_with('=')))
}

fn is_openrouter_url(arg: &str) -> bool {
    let is_url = |s: &str| {
        ["https://openrouter.ai", "http://openrouter.ai"].iter().any(|p| {
            starts_with_ci(s, p) && matches!(s.as_bytes().get(p.len()), None | Some(b'/' | b':'))
        })
    };
    if is_url(arg) {
        return true;
    }
    // --some-option=https://openrouter.ai/...
    arg.strip_prefix("--").and_then(|a| a.split_once('=')).is_some_and(|(opt, value)| {
        !opt.is_empty() && opt.chars().all(|c| is_word(c) || c == '-') && is_url(value)
    })
}

fn is_word(c: char) -> bool {
    c.is_ascii_alphanumeric() || c == '_'
}

/// Up to two `owner/` parts, then a name with an optional `:variant`, and nothing key-like.
fn is_model(value: &str) -> bool {
    let word = |s: &str| !s.is_empty() && s.chars().all(|c| is_word(c) || matches!(c, '.' | '-'));
    let mut parts = value.split('/').rev();
    let last = parts.next().unwrap_or("");
    let (name, variant) = match last.split_once(':') {
        Some((n, v)) => (n, Some(v)),
        None => (last, None),
    };
    let owners: Vec<&str> = parts.collect();
    let key_like = value.split('/').any(|part| {
        ["sk-", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "AIza"].iter().any(|k| starts_with_ci(part, k))
    });
    value.len() <= 120
        && owners.len() <= 2
        && owners.iter().all(|o| word(o))
        && word(name)
        && name.starts_with(|c: char| c.is_ascii_alphanumeric())
        && variant.is_none_or(word)
        && !key_like
}

fn is_openrouter_model(s: &str) -> bool {
    starts_with_ci(s, "openrouter/") || ends_with_ci(s, ":free")
}

pub fn identify(command: &str) -> Option<Agent> {
    if IGNORED.iter().any(|s| command.contains(s)) {
        return None;
    }
    // Split on whitespace like the original, so a path containing spaces is cut the same way.
    let argv: Vec<&str> = command.split_whitespace().collect();
    let index = usize::from(is_runtime(basename(argv.first()?)));
    let entry = argv.get(index).copied().unwrap_or("");
    let lower = basename(entry).to_lowercase();
    let name = [".cjs", ".mjs", ".js", ".py"].iter().find_map(|ext| lower.strip_suffix(ext)).unwrap_or(&lower);

    let mut agent = known(name);
    if entry.contains("@anthropic-ai/claude-code/") {
        agent = Some("Claude");
    }
    if entry.contains("@google/gemini-cli/") {
        agent = Some("Gemini");
    }
    if agent.is_none() && !["openrouter", "aider", "goose", "cline"].contains(&name) {
        return None;
    }

    let mut router = name == "openrouter";
    let mut model = None;
    let mut i = index + 1;
    while let Some(&arg) = argv.get(i) {
        i += 1;
        if starts_prompt(arg) {
            break;
        }
        router |= starts_with_ci(arg, "--openrouter") && matches!(arg.as_bytes().get(12), None | Some(b'-'))
            || arg.eq_ignore_ascii_case("--provider=openrouter")
            || arg == "--provider" && argv.get(i) == Some(&"openrouter")
            || is_openrouter_url(arg);
        let value = if arg == "--model" || arg == "-m" {
            i += 1;
            argv.get(i - 1).copied()
        } else if let Some(v) = arg.strip_prefix("--model=").or_else(|| arg.strip_prefix("-m=")).filter(|v| !v.is_empty()) {
            Some(v)
        } else {
            is_openrouter_model(arg).then_some(arg)
        };
        if let Some(value) = value.filter(|v| is_model(v)) {
            model = Some(value.to_owned());
            router |= is_openrouter_model(value);
        }
    }

    let remote = command.contains("remote-control");
    if router {
        return Some(Agent { agent: "OpenCode", provider: Some("openrouter"), model, remote });
    }
    agent.map(|agent| Agent { agent, provider: None, model, remote })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(cmd: &str) -> Option<(&'static str, bool, Option<String>)> {
        identify(cmd).map(|a| (a.agent, a.provider.is_some(), a.model))
    }

    #[test]
    fn agents() {
        assert_eq!(id("claude"), Some(("Claude", false, None)));
        assert_eq!(id("/opt/bin/Codex --model gpt-5"), Some(("Codex", false, Some("gpt-5".into()))));
        assert_eq!(id("node /x/@google/gemini-cli/dist/index.js"), Some(("Gemini", false, None)));
        assert_eq!(id("python3.12 /x/agy.py"), Some(("Gemini", false, None)));
        assert_eq!(id("node server.js"), None);
        assert_eq!(id("node"), None);
        assert_eq!(id("aider"), None);
        assert_eq!(id(""), None);
        assert_eq!(id("/Applications/Foo Bar/claude"), None);
        assert_eq!(id("claude bg-spare"), None);
        assert!(identify("claude remote-control").unwrap().remote);
    }

    #[test]
    fn openrouter() {
        let free = Some(("OpenCode", true, Some("openrouter/a/b:free".into())));
        assert_eq!(id("aider --model openrouter/a/b:free"), free);
        assert_eq!(id("aider openrouter/a/b:free"), free);
        assert_eq!(id("claude --provider openrouter"), Some(("OpenCode", true, None)));
        assert_eq!(id("claude --base-url=https://openrouter.ai/api"), Some(("OpenCode", true, None)));
        assert_eq!(id("claude https://openrouter.ai.evil.test"), Some(("Claude", false, None)));
        assert_eq!(id("claude --openrouter-key"), Some(("OpenCode", true, None)));
        assert_eq!(id("claude --openrouters"), Some(("Claude", false, None)));
    }

    #[test]
    fn prompts_and_keys_never_become_models() {
        assert_eq!(id("claude -p --model secret"), Some(("Claude", false, None)));
        assert_eq!(id("claude --prompt=x -m y"), Some(("Claude", false, None)));
        assert_eq!(id("claude --permission-mode x -m opus"), Some(("Claude", false, Some("opus".into()))));
        assert_eq!(id("claude -m sk-abc"), Some(("Claude", false, None)));
        assert_eq!(id("claude -m a/ghp_abc"), Some(("Claude", false, None)));
        assert_eq!(id("claude -m a/b/c/d"), Some(("Claude", false, None)));
        assert_eq!(id("claude -m -x"), Some(("Claude", false, None)));
        assert_eq!(id("claude -m"), Some(("Claude", false, None)));
    }
}
