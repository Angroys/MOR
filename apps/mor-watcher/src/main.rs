//! Reports running AI coding agents to an Agent World status bridge.

mod config;
mod identify;
mod procs;
mod snapshot;
mod text;

use config::Config;
use snapshot::{Event, WATCHER_VERSION, Watcher};
use std::{
    env,
    path::PathBuf,
    process::ExitCode,
    thread::sleep,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

const INTERVAL_MS: u64 = 3000;
const HEARTBEAT_MS: u64 = 30_000;
const POST_TIMEOUT: Duration = Duration::from_millis(2500);
/// How long the first CPU measurement lasts.
const FIRST_SAMPLE: Duration = Duration::from_millis(500);

const USAGE: &str = "\
Usage: mor-watcher [--once] [--config FILE]

  --once         Print one snapshot as JSON and exit; nothing is sent
  --config FILE  Names for people, machines and workspaces (see examples/config.json)

Environment: STATUS_BRIDGE_URL, STATUS_BRIDGE_HOST, AGENT_SOURCE, AGENT_LOCATION,
BRIDGE_TOKEN, MOR_WATCHER_CONFIG";

/// Empty counts as unset.
fn var(name: &str) -> Option<String> {
    env::var(name).ok().filter(|v| !v.is_empty())
}

fn now_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_millis() as u64)
}

fn endpoint(url: Option<String>, host: Option<String>, source: &str) -> String {
    let base = url.unwrap_or_else(|| format!("http://{}:5174", host.as_deref().unwrap_or("127.0.0.1")));
    format!("{}/status?source={}", base.trim_end_matches('/'), text::encode_uri_component(source))
}

struct Bridge {
    agent: ureq::Agent,
    endpoint: String,
    token: Option<String>,
}

impl Bridge {
    fn post(&self, events: &[Event]) -> Result<(), String> {
        let body = serde_json::to_vec(events).map_err(|e| e.to_string())?;
        let mut req = self
            .agent
            .post(&self.endpoint)
            .header("Content-Type", "application/json")
            .header("X-Watcher-Version", WATCHER_VERSION);
        if let Some(token) = &self.token {
            req = req.header("Authorization", format!("Bearer {token}"));
        }
        let mut res = req.send(&body[..]).map_err(|e| e.to_string())?;
        if !res.status().is_success() {
            return Err(format!("HTTP {}", res.status().as_u16()));
        }
        // Reading the short reply lets the connection be reused.
        let _ = res.body_mut().read_to_vec();
        Ok(())
    }
}

fn main() -> ExitCode {
    let mut once = false;
    let mut config_path = None;
    let mut args = env::args_os().skip(1);
    while let Some(arg) = args.next() {
        match arg.to_str() {
            Some("--once") => once = true,
            Some("--config") => match args.next() {
                Some(path) => config_path = Some(PathBuf::from(path)),
                None => return usage_error("--config needs a file"),
            },
            Some("-h" | "--help") => {
                println!("{USAGE}");
                return ExitCode::SUCCESS;
            }
            _ => return usage_error(&format!("unknown argument: {}", arg.to_string_lossy())),
        }
    }
    let config = match Config::load(config_path) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("mor-watcher: config: {e}");
            return ExitCode::from(2);
        }
    };

    let source = var("AGENT_SOURCE").unwrap_or_else(|| "mac-mini".into());
    let endpoint = endpoint(var("STATUS_BRIDGE_URL"), var("STATUS_BRIDGE_HOST"), &source);
    let location = var("AGENT_LOCATION").unwrap_or_else(|| "home".into());
    let mut watcher = Watcher::new(config, source, location, env::home_dir().unwrap_or_default());
    watcher.prime();
    sleep(FIRST_SAMPLE);

    if once {
        match serde_json::to_string_pretty(&watcher.snapshot(now_ms())) {
            Ok(json) => println!("{json}"),
            Err(e) => {
                eprintln!("mor-watcher: {e}");
                return ExitCode::FAILURE;
            }
        }
        return ExitCode::SUCCESS;
    }

    let agent = ureq::Agent::config_builder()
        .timeout_global(Some(POST_TIMEOUT))
        .http_status_as_error(false)
        .proxy(None)
        .build()
        .into();
    run(watcher, Bridge { agent, endpoint, token: var("BRIDGE_TOKEN") })
}

fn usage_error(message: &str) -> ExitCode {
    eprintln!("mor-watcher: {message}\n\n{USAGE}");
    ExitCode::from(2)
}

fn run(mut watcher: Watcher, bridge: Bridge) -> ! {
    let mut last_post = 0;
    let mut published = false;
    loop {
        let start = now_ms();
        let events = watcher.snapshot(start);
        // With nothing to report, one empty update clears the old state, then a heartbeat follows.
        if !events.is_empty() || published || start.saturating_sub(last_post) >= HEARTBEAT_MS {
            match bridge.post(&events) {
                Ok(()) => {
                    last_post = start;
                    published = !events.is_empty();
                }
                Err(e) => eprintln!("Status bridge POST failed: {e}"),
            }
        }
        sleep(Duration::from_millis(INTERVAL_MS.saturating_sub(now_ms().saturating_sub(start))));
    }
}

#[cfg(test)]
mod tests {
    use super::endpoint;

    #[test]
    fn endpoints() {
        assert_eq!(endpoint(None, None, "mac-mini"), "http://127.0.0.1:5174/status?source=mac-mini");
        assert_eq!(endpoint(None, Some("bridge.test".into()), "a b"), "http://bridge.test:5174/status?source=a%20b");
        assert_eq!(endpoint(Some("https://x.test/b//".into()), Some("y".into()), "m"), "https://x.test/b/status?source=m");
    }
}
