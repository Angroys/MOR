// SPDX-License-Identifier: GPL-3.0-only

//! Runs the real program against its simulated SMC and stops it with real signals.
//! Nothing here can reach the hardware: every run passes `--simulate` or must be refused.

use std::io::{BufRead, BufReader, Read};
use std::process::{Command, Stdio};

const PROGRAM: &str = env!("CARGO_BIN_EXE_mor-fanbar");

#[test]
fn every_termination_signal_restores_automatic_mode() {
    for signal in ["INT", "TERM", "HUP", "QUIT", "TSTP"] {
        let mut child = Command::new(PROGRAM)
            .args(["control", "--simulate", "--preset", "balanced"])
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut output = BufReader::new(child.stdout.take().unwrap());
        let mut first = String::new();
        output.read_line(&mut first).unwrap();
        assert!(first.contains("fan 1 -> "), "{first}");

        let id = child.id().to_string();
        let sent = Command::new("kill")
            .args([&format!("-{signal}"), &id])
            .status();
        assert!(sent.unwrap().success());
        let mut rest = String::new();
        output.read_to_string(&mut rest).unwrap();
        assert!(
            rest.contains("fans handed back to macOS"),
            "{signal}: {rest}"
        );
        assert!(child.wait().unwrap().success(), "{signal}");
    }
}

#[test]
fn control_is_refused_without_the_flag() {
    for args in [&["control", "--rpm", "3000"][..], &["restore"]] {
        let output = Command::new(PROGRAM).args(args).output().unwrap();
        assert!(!output.status.success());
        assert!(String::from_utf8_lossy(&output.stderr).contains("--enable-fan-writes"));
    }
}
