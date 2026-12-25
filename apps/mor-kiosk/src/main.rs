//! Shows a website full screen on an external display, and keeps it there.

mod app;
mod cdp;
mod chrome;
mod config;
mod screens;
mod site;

use config::Command;
use objc2::MainThreadMarker;
use std::process::ExitCode;

fn main() -> ExitCode {
    let mtm = MainThreadMarker::new().expect("main runs on the main thread");
    match config::from_env() {
        Ok(Command::Run(config)) => app::run(config, mtm),
        Ok(Command::ListDisplays) => screens::list(mtm),
        Ok(Command::Help) => println!("{}", config::USAGE),
        Err(e) => {
            eprintln!("mor-kiosk: {e}\n\n{}", config::USAGE);
            return ExitCode::from(2);
        }
    }
    ExitCode::SUCCESS
}
