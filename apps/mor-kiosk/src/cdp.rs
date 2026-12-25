//! What to say to Chrome over the DevTools protocol, as a state machine without any I/O.

use crate::site::same_site;
use serde_json::{Value, json};

/// Bad answers in a row before a reload: about 12 seconds, enough for a normal load.
const MAX_STRIKES: u32 = 6;
/// Checks in a row without any page (its window was closed) before Chrome is restarted.
const MAX_MISSING: u32 = 15;

/// Counts failed health checks.
#[derive(Default)]
pub struct Strikes(u32);

impl Strikes {
    /// True when the page has been bad for too long and should be loaded again.
    pub fn record(&mut self, healthy: bool) -> bool {
        self.0 = if healthy { 0 } else { self.0 + 1 };
        let reload = self.0 >= MAX_STRIKES;
        if reload {
            self.0 = 0;
        }
        reload
    }
}

#[derive(Debug, PartialEq)]
pub enum Action {
    Send(String),
    Log(String),
    Restart,
}

pub struct Cdp {
    url: String,
    script: String,
    health: String,
    next_id: u64,
    attach_id: Option<u64>,
    health_id: Option<u64>,
    session: Option<String>,
    strikes: Strikes,
    missing: u32,
    out: Vec<Action>,
}

impl Cdp {
    pub fn new(url: &str, script: &str, health: &str) -> Self {
        let mut cdp = Self {
            url: url.into(),
            // Same moment as a WebKit "document end" script: the page's own markup is in place.
            script: format!("addEventListener('DOMContentLoaded', () => {{\n{script}\n}});"),
            health: health.into(),
            next_id: 0,
            attach_id: None,
            health_id: None,
            session: None,
            strikes: Strikes::default(),
            missing: 0,
            out: Vec::new(),
        };
        cdp.send("Target.setDiscoverTargets", json!({ "discover": true }));
        cdp
    }

    /// Everything that should happen now, in order.
    pub fn take_actions(&mut self) -> Vec<Action> {
        std::mem::take(&mut self.out)
    }

    fn send(&mut self, method: &str, params: Value) -> u64 {
        self.next_id += 1;
        let mut msg = json!({ "id": self.next_id, "method": method, "params": params });
        if let Some(s) = self.session.as_ref().filter(|_| !method.starts_with("Target.")) {
            msg["sessionId"] = json!(s);
        }
        self.out.push(Action::Send(msg.to_string()));
        self.next_id
    }

    pub fn reload(&mut self) {
        if self.session.is_some() {
            self.send("Page.navigate", json!({ "url": self.url }));
        }
    }

    /// "Loaded" is not enough: ask the page itself, and load the site again if it stays bad.
    pub fn check(&mut self) {
        if self.session.is_none() {
            self.missing += 1;
            if self.missing >= MAX_MISSING {
                self.missing = 0;
                self.out.push(Action::Log("chrome has no page, restarting it".into()));
                self.out.push(Action::Restart);
            } else if self.attach_id.is_none() {
                self.send("Target.getTargets", json!({}));
            }
            return;
        }
        if self.health_id.is_some() {
            self.record(false); // the last question was never answered
        }
        let id = self.send("Runtime.evaluate", json!({ "expression": self.health, "returnByValue": true }));
        self.health_id = Some(id);
    }

    fn record(&mut self, healthy: bool) {
        if self.strikes.record(healthy) {
            self.out.push(Action::Log("page is blank or broken, reloading".into()));
            self.reload();
        }
    }

    fn attach(&mut self, target: &Value) {
        if self.session.is_none() && self.attach_id.is_none() && target["type"] == "page" {
            let id = self.send("Target.attachToTarget", json!({ "targetId": target["targetId"], "flatten": true }));
            self.attach_id = Some(id);
        }
    }

    pub fn handle(&mut self, msg: &Value) {
        if let Some(id) = msg["id"].as_u64() {
            self.handle_reply(id, &msg["result"]);
            return;
        }
        let params = &msg["params"];
        let from_page = self.session.is_some() && msg["sessionId"].as_str() == self.session.as_deref();
        match msg["method"].as_str().unwrap_or_default() {
            "Target.targetCreated" => self.attach(&params["targetInfo"]),
            "Target.detachedFromTarget" if params["sessionId"].as_str() == self.session.as_deref() => {
                self.session = None;
                self.health_id = None;
            }
            "Page.frameNavigated" if from_page && params["frame"]["parentId"].is_null() => {
                let url = params["frame"]["url"].as_str().unwrap_or_default();
                if same_site(url, &self.url) {
                    self.out.push(Action::Log(format!("loaded {url}")));
                } else if !url.starts_with("about:") && !url.starts_with("chrome-error:") {
                    // Chrome's own blank and error pages are left to the health check.
                    self.reload();
                }
            }
            "Page.javascriptDialogOpening" if from_page => {
                self.send("Page.handleJavaScriptDialog", json!({ "accept": true }));
            }
            _ => {}
        }
    }

    fn handle_reply(&mut self, id: u64, result: &Value) {
        if self.attach_id == Some(id) {
            self.attach_id = None;
            if let Some(session) = result["sessionId"].as_str() {
                self.session = Some(session.into());
                self.missing = 0;
                self.strikes = Strikes::default();
                self.send("Page.enable", json!({}));
                self.send("Page.addScriptToEvaluateOnNewDocument", json!({ "source": self.script }));
                self.reload();
            }
        } else if self.health_id == Some(id) {
            self.health_id = None;
            self.record(result["result"]["value"] == true);
        } else if let Some(targets) = result["targetInfos"].as_array() {
            targets.iter().for_each(|t| self.attach(t));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sent(cdp: &mut Cdp) -> Vec<Value> {
        let sends = cdp.take_actions().into_iter().filter_map(|a| match a {
            Action::Send(s) => Some(serde_json::from_str(&s).unwrap()),
            _ => None,
        });
        sends.collect()
    }

    fn methods(cdp: &mut Cdp) -> Vec<String> {
        sent(cdp).iter().map(|m| m["method"].as_str().unwrap().to_owned()).collect()
    }

    fn attached() -> Cdp {
        let mut c = Cdp::new("http://a.test/", "inject()", "ok()");
        assert_eq!(methods(&mut c), ["Target.setDiscoverTargets"]);
        c.handle(&json!({"method": "Target.targetCreated", "params": {"targetInfo": {"type": "service_worker", "targetId": "W"}}}));
        assert!(sent(&mut c).is_empty());
        let page = json!({"method": "Target.targetCreated", "params": {"targetInfo": {"type": "page", "targetId": "T"}}});
        c.handle(&page);
        c.handle(&page);
        let m = sent(&mut c);
        assert_eq!((m.len(), &m[0]["params"]["targetId"]), (1, &json!("T")));
        c.handle(&json!({"id": m[0]["id"], "result": {"sessionId": "S"}}));
        let m = sent(&mut c);
        assert_eq!(m.len(), 3);
        assert!(m.iter().all(|m| m["sessionId"] == "S"));
        assert!(m[1]["params"]["source"].as_str().unwrap().contains("inject()"));
        assert_eq!(m[2]["params"]["url"], "http://a.test/");
        c
    }

    fn navigated(url: &str) -> Value {
        json!({"method": "Page.frameNavigated", "sessionId": "S", "params": {"frame": {"url": url}}})
    }

    #[test]
    fn stays_on_the_site() {
        let mut c = attached();
        c.handle(&navigated("http://a.test/x"));
        assert_eq!(c.take_actions(), [Action::Log("loaded http://a.test/x".into())]);
        c.handle(&navigated("chrome-error://chromewebdata/"));
        assert!(c.take_actions().is_empty());
        c.handle(&navigated("http://b.test/"));
        assert_eq!(methods(&mut c), ["Page.navigate"]);
        let mut frame = navigated("http://b.test/");
        frame["params"]["frame"]["parentId"] = json!("P");
        c.handle(&frame);
        assert!(c.take_actions().is_empty());
        c.handle(&json!({"method": "Page.javascriptDialogOpening", "sessionId": "S", "params": {}}));
        assert_eq!(methods(&mut c), ["Page.handleJavaScriptDialog"]);
    }

    #[test]
    fn reloads_after_six_bad_or_missing_answers() {
        for answered in [true, false] {
            let mut c = attached();
            let mut reloads = 0;
            for _ in 0..7 {
                c.check();
                for m in sent(&mut c) {
                    if m["method"] == "Page.navigate" {
                        reloads += 1;
                    } else if answered {
                        c.handle(&json!({"id": m["id"], "result": {"result": {"value": false}}}));
                        reloads += methods(&mut c).len();
                    }
                }
            }
            assert_eq!(reloads, 1, "answered: {answered}");
        }
        let mut c = attached();
        for _ in 0..20 {
            c.check();
            let m = sent(&mut c);
            assert_eq!(m.len(), 1);
            c.handle(&json!({"id": m[0]["id"], "result": {"result": {"value": true}}}));
        }
    }

    #[test]
    fn finds_a_new_page_or_restarts() {
        let mut c = attached();
        c.handle(&json!({"method": "Target.detachedFromTarget", "params": {"sessionId": "S"}}));
        c.check();
        let m = sent(&mut c);
        assert_eq!(m[0]["method"], "Target.getTargets");
        assert!(m[0]["sessionId"].is_null());
        c.handle(&json!({"id": m[0]["id"], "result": {"targetInfos": []}}));
        for _ in 0..13 {
            c.check();
            assert_eq!(methods(&mut c), ["Target.getTargets"]);
        }
        c.check();
        assert!(c.take_actions().contains(&Action::Restart));
    }
}
