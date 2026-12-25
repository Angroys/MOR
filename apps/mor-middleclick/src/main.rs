//! Turns a three-finger click or tap into a middle click.
//!
//! A Rust port of MiddleClick by Arthur Ginzburg and contributors.
//! SPDX-License-Identifier: GPL-3.0-only

mod controller;
mod events;
mod gesture;
mod menu;
mod multitouch;
mod settings;

use std::process::ExitCode;
use std::time::Duration;

use objc2::MainThreadMarker;
use objc2::runtime::ProtocolObject;
use objc2_app_kit::{NSApplication, NSApplicationActivationPolicy};

const USAGE: &str = "usage: mor-middleclick [--check | --dry-run [SECONDS]]

  --check              print whether Accessibility access is granted
  --dry-run [SECONDS]  watch touches without changing or posting any event, saving settings or
                       asking for permission; quit after SECONDS (10 by default)";

fn main() -> ExitCode {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let arguments: Vec<&str> = arguments.iter().map(String::as_str).collect();
    let dry_run = match arguments[..] {
        [] => None,
        ["--check"] => {
            // SAFETY: only reads the permission.
            let trusted = unsafe { objc2_application_services::AXIsProcessTrusted() };
            println!(
                "Accessibility: {}",
                if trusted { "granted" } else { "not granted" }
            );
            return if trusted {
                ExitCode::SUCCESS
            } else {
                ExitCode::FAILURE
            };
        }
        ["--dry-run"] => Some(10),
        ["--dry-run", seconds] if seconds.parse::<u32>().is_ok() => seconds.parse().ok(),
        _ => {
            eprintln!("{USAGE}");
            return ExitCode::FAILURE;
        }
    };
    let Some(mtm) = MainThreadMarker::new() else {
        return ExitCode::FAILURE;
    };
    if dry_run.is_some() {
        events::set_dry_run();
    }

    let app = NSApplication::sharedApplication(mtm);
    app.setActivationPolicy(NSApplicationActivationPolicy::Accessory);
    if let Err(error) = controller::start() {
        controller::log(&error);
        return ExitCode::FAILURE;
    }
    let tray = menu::Tray::new(mtm);
    // The delegate is not retained by the application; `tray` lives until `run` returns.
    app.setDelegate(Some(ProtocolObject::from_ref(&*tray)));

    if let Some(seconds) = dry_run {
        controller::log(&format!(
            "dry run, Accessibility granted: {}",
            controller::trusted()
        ));
        controller::after(Duration::from_secs(seconds), || {
            controller::log(&format!(
                "dry run done, {} touch frames",
                events::frames_seen()
            ));
            std::process::exit(0);
        });
    } else if controller::trusted() {
        controller::after(Duration::from_millis(100), menu::warn_about_conflicts);
    } else {
        controller::ask_for_permission();
    }
    app.run();
    ExitCode::SUCCESS
}
