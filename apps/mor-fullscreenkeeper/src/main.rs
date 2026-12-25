//! Reopens apps in full screen when they were quit in full screen.
//!
//! A Rust port of FullscreenKeeper by fratayaydn.
//! SPDX-License-Identifier: MIT

mod agent;
mod ax;
mod fn_f;
mod menu;
mod policy;
mod settings;
mod spaces;

use std::process::ExitCode;
use std::ptr::NonNull;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};

use block2::RcBlock;
use objc2::MainThreadMarker;
use objc2::runtime::ProtocolObject;
use objc2_app_kit::{NSApplication, NSApplicationActivationPolicy};
use objc2_application_services::{
    AXIsProcessTrusted, AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt,
};
use objc2_core_foundation::{CFBoolean, CFDictionary};
use objc2_foundation::{
    NSDistributedNotificationCenter, NSNotification, NSOperationQueue, NSString,
};

use crate::settings::Settings;

const USAGE: &str = "usage: mor-fullscreenkeeper [--check | --status | --dry-run [SECONDS]]

  --check              print whether Accessibility access is granted
  --status             print the settings and the remembered apps
  --dry-run [SECONDS]  print launches and full-screen Spaces, without using Accessibility, changing
                       any window or saving anything; quit after SECONDS (10 by default)";

static TRUSTED: AtomicBool = AtomicBool::new(false);
static DRY_RUN: AtomicBool = AtomicBool::new(false);

pub fn dry_run() -> bool {
    DRY_RUN.load(Relaxed)
}

/// Prints in a dry run only. The app keeps no logs.
pub fn log(message: impl FnOnce() -> String) {
    if dry_run() {
        eprintln!("mor-fullscreenkeeper: {}", message());
    }
}

pub fn trusted() -> bool {
    TRUSTED.load(Relaxed)
}

fn is_trusted() -> bool {
    // SAFETY: takes no arguments and only reads the permission.
    unsafe { AXIsProcessTrusted() }
}

/// Reads the permission again and starts or stops the features when it changed.
pub fn check_permission() {
    let trusted = is_trusted() && !dry_run();
    if TRUSTED.swap(trusted, Relaxed) != trusted {
        agent::configure(agent::settings(), trusted);
        update_fn_f();
    }
}

pub fn update_fn_f() {
    fn_f::update(agent::settings().force_fn_f && trusted());
}

fn ask_for_permission() {
    // SAFETY: a constant exported by the framework, and a dictionary of the documented types.
    unsafe {
        let options =
            CFDictionary::from_slices(&[kAXTrustedCheckOptionPrompt], &[CFBoolean::new(true)]);
        AXIsProcessTrustedWithOptions(Some(options.as_opaque()));
    }
}

/// macOS announces changes to the Accessibility list. The new value can arrive a little later.
fn observe_permission() {
    let block = RcBlock::new(|_: NonNull<NSNotification>| {
        check_permission();
        for delay in [0.5, 2.0] {
            agent::after(delay, check_permission);
        }
    });
    // SAFETY: the block takes one notification and always runs on the main queue.
    let token = unsafe {
        NSDistributedNotificationCenter::defaultCenter().addObserverForName_object_queue_usingBlock(
            Some(&NSString::from_str("com.apple.accessibility.api")),
            None,
            Some(&NSOperationQueue::mainQueue()),
            &block,
        )
    };
    // The observer lives as long as the app.
    std::mem::forget(token);
}

fn print_status() {
    let settings = Settings::load();
    let on = |value| if value { "on" } else { "off" };
    println!("Remember full screen: {}", on(settings.reopen));
    println!("Force fn-F: {}", on(settings.force_fn_f));
    for (title, apps) in [
        ("Reopens in full screen", &settings.remembered),
        ("Ignored apps", &settings.ignored),
    ] {
        println!("{title}:");
        if apps.is_empty() {
            println!("  None");
        }
        for (bundle, name) in apps {
            println!("  {name} ({bundle})");
        }
    }
}

fn main() -> ExitCode {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let arguments: Vec<&str> = arguments.iter().map(String::as_str).collect();
    let dry_run = match arguments[..] {
        [] => None,
        ["--check"] => {
            let trusted = is_trusted();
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
        ["--status"] => {
            print_status();
            return ExitCode::SUCCESS;
        }
        ["--dry-run"] => Some(10_u32),
        ["--dry-run", seconds] if seconds.parse::<u32>().is_ok() => seconds.parse::<u32>().ok(),
        _ => {
            eprintln!("{USAGE}");
            return ExitCode::FAILURE;
        }
    };
    let Some(mtm) = MainThreadMarker::new() else {
        return ExitCode::FAILURE;
    };
    DRY_RUN.store(dry_run.is_some(), Relaxed);
    TRUSTED.store(is_trusted() && dry_run.is_none(), Relaxed);

    let app = NSApplication::sharedApplication(mtm);
    app.setActivationPolicy(NSApplicationActivationPolicy::Accessory);
    agent::configure(Settings::load(), trusted());
    update_fn_f();
    observe_permission();
    let tray = menu::Tray::new(mtm);
    // The delegate is not retained by the application; `tray` lives until `run` returns.
    app.setDelegate(Some(ProtocolObject::from_ref(&*tray)));

    if let Some(seconds) = dry_run {
        agent::after(f64::from(seconds), || std::process::exit(0));
    } else if !trusted() {
        ask_for_permission();
    }
    app.run();
    ExitCode::SUCCESS
}
