//! Turns the process list into bridge events.

use crate::{
    config::Config,
    identify::{Agent, identify},
    procs::{Info, Procs},
    text::clean_title,
};
use serde::Serialize;
use serde_json::Value;
use std::{collections::HashMap, fs, path::PathBuf, time::Instant};

pub const WATCHER_VERSION: &str = "2.0.0";
/// CPU share, in percent of one core, above which a session counts as working.
const ACTIVE_PERCENT: f64 = 0.5;
/// A session stays "working" this long after its last activity.
const ACTIVE_GRACE_MS: u64 = 20_000;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Event {
    source: String,
    watcher_version: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    provider: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    model: Option<String>,
    person: String,
    agent: &'static str,
    project: Option<String>,
    tag: String,
    task: String,
    status: &'static str,
    subagents: u32,
    progress: u32,
    location: String,
}

struct Session {
    pid: i32,
    info: Agent,
    cwd: String,
    active: bool,
}

struct Seen {
    cpu_ns: u64,
    at: Instant,
    last_active_ms: Option<u64>,
}

pub struct Watcher {
    pub config: Config,
    pub source: String,
    pub location: String,
    pub home: PathBuf,
    procs: Procs,
    /// Keyed by pid and start time, so a reused pid starts fresh.
    seen: HashMap<(i32, u64), Seen>,
}

/// CPU use since the previous poll or, for a process not seen before, since it started.
fn cpu_percent(now: &Info, before: Option<(u64, f64)>, now_ms: u64) -> f64 {
    let (used_ns, wall_ns) = match before {
        Some((cpu, wall)) => (now.cpu_ns.saturating_sub(cpu), wall),
        None => (now.cpu_ns, now_ms.saturating_mul(1000).saturating_sub(now.started_us) as f64 * 1000.0),
    };
    if wall_ns > 0.0 { used_ns as f64 / wall_ns * 100.0 } else { 0.0 }
}

impl Watcher {
    pub fn new(config: Config, source: String, location: String, home: PathBuf) -> Self {
        Self { config, source, location, home, procs: Procs::new(), seen: HashMap::new() }
    }

    fn sessions(&mut self, now_ms: u64) -> Vec<Session> {
        let mut found = Vec::new();
        for pid in self.procs.pids() {
            let Some(info) = self.procs.command(pid).and_then(|c| identify(&c)) else { continue };
            let Some(facts) = self.procs.info(pid) else { continue };
            found.push((pid, info, facts));
        }
        // The order ps lists processes in: terminal, then pid.
        found.sort_by_key(|(pid, _, f)| (f.tdev, *pid));

        let mut seen = HashMap::with_capacity(found.len());
        let sessions = found
            .into_iter()
            .map(|(pid, info, facts)| {
                let key = (pid, facts.started_us);
                let old = self.seen.get(&key);
                let at = Instant::now();
                let before = old.map(|o| (o.cpu_ns, at.duration_since(o.at).as_nanos() as f64));
                let ticked = info.remote || cpu_percent(&facts, before, now_ms) > ACTIVE_PERCENT;
                let last_active_ms = if ticked { Some(now_ms) } else { old.and_then(|o| o.last_active_ms) };
                let active = last_active_ms.is_some_and(|t| now_ms.saturating_sub(t) < ACTIVE_GRACE_MS);
                seen.insert(key, Seen { cpu_ns: facts.cpu_ns, at, last_active_ms });
                Session { pid, info, cwd: self.procs.cwd(pid), active }
            })
            .collect();
        self.seen = seen;
        sessions
    }

    /// Records CPU times, so that the next snapshot has something to compare with.
    pub fn prime(&mut self) {
        self.sessions(0);
        self.seen.values_mut().for_each(|s| s.last_active_ms = None);
    }

    pub fn snapshot(&mut self, now_ms: u64) -> Vec<Event> {
        let sessions = self.sessions(now_ms);
        self.events(sessions)
    }

    fn events(&self, sessions: Vec<Session>) -> Vec<Event> {
        let mut groups: Vec<Vec<Session>> = Vec::new();
        for s in sessions {
            match groups.iter_mut().find(|g| g[0].info == s.info && g[0].cwd == s.cwd) {
                Some(group) => group.push(s),
                None => groups.push(vec![s]),
            }
        }
        let mut out = Vec::new();
        for mut group in groups {
            // Pid order, so a session keeps the same #N across polls.
            group.sort_by_key(|s| s.pid);
            let cwd = group[0].cwd.clone();
            let (project, tag) = self.config.workspace(&cwd);
            let branch = git_branch(&cwd).map(|b| format!(" ({b})")).unwrap_or_default();
            let device = &self.config.device;
            for (i, s) in group.into_iter().enumerate() {
                let suffix = if i > 0 { format!(" #{}", i + 1) } else { String::new() };
                let title = if s.info.agent == "Claude" { self.claude_title(s.pid, &cwd) } else { String::new() };
                let task = if title.is_empty() {
                    let label = project.as_deref().unwrap_or(s.info.agent);
                    let state = match (s.info.remote, s.active) {
                        (true, _) => "remote-control",
                        (false, true) => "working in",
                        (false, false) => "standby in",
                    };
                    clean_title(&format!("{device} {state} {label}{branch}{suffix}"))
                } else {
                    clean_title(&format!("{device} · {title}{suffix}"))
                };
                out.push(Event {
                    source: self.source.clone(),
                    watcher_version: WATCHER_VERSION,
                    provider: s.info.provider,
                    model: s.info.model,
                    person: self.config.person.clone(),
                    agent: s.info.agent,
                    project: project.clone(),
                    tag: if i == 0 { tag.clone() } else { format!("{tag}#{}", i + 1) },
                    task,
                    status: if s.active { "working" } else { "waiting" },
                    subagents: 0,
                    progress: 50,
                    location: self.location.clone(),
                });
            }
        }
        out
    }

    fn claude_title(&self, pid: i32, cwd: &str) -> String {
        fs::read(self.home.join(format!(".claude/sessions/{pid}.json")))
            .ok()
            .and_then(|raw| serde_json::from_slice(&raw).ok())
            .map(|data| session_title(&data, cwd))
            .unwrap_or_default()
    }
}

/// JavaScript truthiness.
fn truthy(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Number(n) => n.as_f64() != Some(0.0),
        Value::String(s) => !s.is_empty(),
        Value::Array(_) | Value::Object(_) => true,
    }
}

/// The title the user gave a Claude session; names Claude derived by itself are not used.
fn session_title(data: &Value, cwd: &str) -> String {
    let title = |v: &Value| v.as_str().map(clean_title).unwrap_or_default();
    if truthy(&data["cwd"]) && !cwd.is_empty() && data["cwd"] != cwd {
        return String::new();
    }
    if truthy(&data["customTitle"]) {
        return title(&data["customTitle"]);
    }
    if truthy(&data["name"]) && truthy(&data["nameSource"]) && data["nameSource"] != "derived" {
        return title(&data["name"]);
    }
    String::new()
}

fn git_branch(dir: &str) -> Option<String> {
    let head = fs::read_to_string(format!("{dir}/.git/HEAD")).ok()?;
    head.trim().strip_prefix("ref: refs/heads/").map(str::to_owned)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn watcher() -> Watcher {
        Watcher::new(Config::default(), "src".into(), "home".into(), "/nonexistent".into())
    }

    fn session(pid: i32, cmd: &str, cwd: &str, active: bool) -> Session {
        Session { pid, info: identify(cmd).unwrap(), cwd: cwd.into(), active }
    }

    #[test]
    fn groups_by_first_seen_and_numbers_by_pid() {
        let events = watcher().events(vec![
            session(9, "claude", "/nonexistent/app", true),
            session(5, "codex -m gpt-5", "/", false),
            session(3, "claude", "/nonexistent/app", false),
        ]);
        let brief: Vec<_> = events.iter().map(|e| (e.task.as_str(), e.tag.as_str(), e.status)).collect();
        assert_eq!(
            brief,
            [
                ("Mac mini standby in app", "main", "waiting"),
                ("Mac mini working in app #2", "main#2", "working"),
                ("Mac mini standby in Codex", "main", "waiting"),
            ]
        );
    }

    #[test]
    fn json_fields_match_the_original() {
        let events = watcher().events(vec![session(1, "aider -m openrouter/x", "/", true)]);
        assert_eq!(
            serde_json::to_string(&events).unwrap(),
            r#"[{"source":"src","watcherVersion":"2.0.0","provider":"openrouter","model":"openrouter/x","person":"Mac user","agent":"OpenCode","project":null,"tag":"main","task":"Mac mini working in OpenCode","status":"working","subagents":0,"progress":50,"location":"home"}]"#
        );
    }

    #[test]
    fn titles() {
        assert_eq!(session_title(&json!({"customTitle": "Fix", "cwd": "/a"}), "/a"), "Fix");
        assert_eq!(session_title(&json!({"customTitle": "Fix", "cwd": "/a"}), "/b"), "");
        assert_eq!(session_title(&json!({"name": "N", "nameSource": "user"}), "/b"), "N");
        assert_eq!(session_title(&json!({"name": "N", "nameSource": "derived"}), "/b"), "");
        assert_eq!(session_title(&json!({"name": "N"}), "/b"), "");
    }

    #[test]
    fn cpu_share() {
        let info = Info { tdev: 0, started_us: 1_000_000, cpu_ns: 30_000_000 };
        assert_eq!(cpu_percent(&info, Some((0, 3e9)), 0), 1.0);
        assert_eq!(cpu_percent(&info, None, 4_000), 1.0);
        assert_eq!(cpu_percent(&info, Some((0, 0.0)), 0), 0.0);
    }
}
