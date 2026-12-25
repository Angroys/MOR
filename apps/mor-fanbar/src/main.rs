// SPDX-License-Identifier: GPL-3.0-only
// Derived from FanBar (https://github.com/helson-lin/FanBar), Copyright 2024-2026 Jarin He.

//! Menu bar temperature and fan monitor, with a guarded command line fan controller.

#[cfg(not(target_os = "macos"))]
compile_error!("mor-fanbar needs macOS");

mod control;
mod curve;
mod driver;
mod hid;
mod menubar;
mod power;
mod sensors;
mod sim;
mod smc;
mod stop;

use std::fmt::Write as _;
use std::io::Write as _;
use std::process::ExitCode;
use std::sync::Arc;

use control::Plan;
use curve::{Curve, Preset};
use driver::{Fan, FanDriver, UnlockTiming};
use sensors::{SensorReader, Temperatures};
use smc::{AppleSmc, FanWriteConsent, SmcRead, SmcWrite, WritableAppleSmc};

const USAGE: &str = "\
mor-fanbar: temperatures and fans in the menu bar

  mor-fanbar                 show the menu bar item (read only)
  mor-fanbar status [--json] print temperatures and fan speeds once (read only)
  mor-fanbar sensors         print every sensor that is used, unfiltered (read only)
  mor-fanbar curve PLAN      print the speeds a curve gives (read only)
  mor-fanbar control PLAN    control the fans until Ctrl-C (see below)
  mor-fanbar restore         hand the fans back to macOS

PLAN is one of
  --preset silent|balanced|performance|extreme
  --curve 45:0,60:30,85:100  degrees Celsius : percent of maximum speed
  --rpm N                    fixed speed (control only)

control and restore change hardware settings and can damage a Mac. They refuse to run
without --enable-fan-writes and root. With --simulate they use a made-up SMC instead.
";

#[derive(Default)]
struct Options {
    command: Option<String>,
    plan: Option<Plan>,
    json: bool,
    enable_fan_writes: bool,
    simulate: bool,
    help: bool,
}

fn parse(args: impl Iterator<Item = String>) -> Result<Options, String> {
    let mut options = Options::default();
    let mut args = args;
    while let Some(arg) = args.next() {
        let mut value = || args.next().ok_or(format!("{arg} needs a value"));
        let plan = match arg.as_str() {
            "--json" => {
                options.json = true;
                continue;
            }
            "--enable-fan-writes" => {
                options.enable_fan_writes = true;
                continue;
            }
            "--simulate" => {
                options.simulate = true;
                continue;
            }
            "-h" | "--help" | "help" => {
                options.help = true;
                continue;
            }
            "--preset" => {
                let name = value()?;
                Plan::Curve(
                    Preset::from_name(&name)
                        .ok_or(format!("unknown preset {name}"))?
                        .curve(),
                )
            }
            "--curve" => Plan::Curve(Curve::parse(&value()?)?),
            "--rpm" => match value()?.parse::<f32>() {
                Ok(rpm) if rpm.is_finite() && rpm > 0.0 => Plan::Fixed(rpm),
                _ => return Err("--rpm needs a positive number".into()),
            },
            command if !command.starts_with('-') && options.command.is_none() => {
                options.command = Some(arg);
                continue;
            }
            _ => return Err(format!("unexpected argument {arg}")),
        };
        if options.plan.replace(plan).is_some() {
            return Err("give only one of --preset, --curve and --rpm".into());
        }
    }
    let controls = matches!(options.command.as_deref(), Some("control" | "restore"));
    if (options.enable_fan_writes || options.simulate) && !controls {
        return Err("--enable-fan-writes and --simulate belong to control and restore".into());
    }
    if options.enable_fan_writes && options.simulate {
        return Err("--enable-fan-writes and --simulate exclude each other".into());
    }
    Ok(options)
}

fn degrees(value: Option<f64>) -> String {
    value.map_or("not available".into(), |celsius| format!("{celsius:.1} °C"))
}

fn status_text(t: &Temperatures, fans: &[Fan]) -> String {
    let mut out = String::new();
    let rows = [
        ("CPU average", t.cpu),
        ("CPU hottest", t.cpu_hottest),
        ("GPU", t.gpu),
        ("SSD", t.ssd),
        ("Battery", t.battery),
    ];
    for (name, value) in rows {
        let _ = writeln!(out, "{name:<12} {}", degrees(value));
    }
    for fan in fans {
        let name = format!("Fan {}", fan.index + 1);
        let _ = writeln!(
            out,
            "{name:<12} {:.0} rpm (limits {:.0} to {:.0})",
            fan.actual, fan.minimum, fan.maximum
        );
    }
    if fans.is_empty() {
        out.push_str("Fans         none in this Mac\n");
    }
    out
}

fn status_json(t: &Temperatures, fans: &[Fan]) -> String {
    let number = |value: Option<f64>| value.map_or("null".into(), |v| format!("{v:.1}"));
    let fans: Vec<_> = fans
        .iter()
        .map(|f| {
            let (rpm, min, max) = (f.actual, f.minimum, f.maximum);
            format!("{{\"rpm\":{rpm:.0},\"minimum\":{min:.0},\"maximum\":{max:.0}}}")
        })
        .collect();
    format!(
        "{{\"celsius\":{{\"cpu\":{},\"cpu_hottest\":{},\"gpu\":{},\"ssd\":{},\"battery\":{}}},\"fans\":[{}]}}\n",
        number(t.cpu),
        number(t.cpu_hottest),
        number(t.gpu),
        number(t.ssd),
        number(t.battery),
        fans.join(",")
    )
}

fn curve_text(curve: &Curve, fans: &[Fan]) -> Result<String, String> {
    let mut out = String::new();
    for celsius in (30..=100).step_by(5) {
        let fraction = curve.fraction_at(celsius.into());
        let _ = write!(out, "{celsius:>3} °C {:>4.0} %", fraction * 100.0);
        for fan in fans {
            let rpm = driver::target_rpm(fraction, fan).map_err(|e| e.to_string())?;
            let _ = write!(out, "  fan {}: {rpm:.0} rpm", fan.index + 1);
        }
        out.push('\n');
    }
    Ok(out)
}

/// The only place that opens an SMC for writing.
fn writable_smc(options: &Options) -> Result<Arc<dyn SmcWrite>, String> {
    if options.simulate {
        return Ok(Arc::new(sim::SimSmc::apple_silicon()));
    }
    let consent = FanWriteConsent::from_flag(options.enable_fan_writes).ok_or(
        "this changes hardware settings and can damage the Mac. \
         Pass --enable-fan-writes to allow it, or --simulate to try it safely",
    )?;
    // SAFETY: geteuid has no preconditions.
    if unsafe { libc::geteuid() } != 0 {
        return Err("fan control needs root".into());
    }
    Ok(Arc::new(
        WritableAppleSmc::open(consent).map_err(|e| e.to_string())?,
    ))
}

fn run(options: Options) -> Result<String, String> {
    if options.help {
        return Ok(USAGE.into());
    }
    let open = || AppleSmc::open().map(Arc::new).map_err(|e| e.to_string());
    let command = options.command.as_deref().unwrap_or("menubar");
    if options.plan.is_some() && !matches!(command, "control" | "curve") {
        return Err(format!("{command} does not take a plan"));
    }
    match command {
        "menubar" => menubar::run(open()?).map(|()| String::new()),
        "status" => {
            let smc = open()?;
            let fans = driver::read_fans(&*smc).map_err(|e| e.to_string())?;
            let temperatures = SensorReader::new(smc, true).read();
            let show = if options.json {
                status_json
            } else {
                status_text
            };
            Ok(show(&temperatures, &fans))
        }
        "sensors" => {
            let details = SensorReader::new(open()?, true).details();
            Ok(details
                .iter()
                .fold(String::new(), |mut out, (name, celsius)| {
                    let _ = writeln!(out, "{celsius:>7.2} °C  {name}");
                    out
                }))
        }
        "curve" => match &options.plan {
            Some(Plan::Curve(curve)) => {
                let fans = open()
                    .and_then(|smc: Arc<AppleSmc>| {
                        driver::read_fans(&*smc as &dyn SmcRead).map_err(|e| e.to_string())
                    })
                    .unwrap_or_default();
                curve_text(curve, &fans)
            }
            _ => Err("curve needs --preset or --curve".into()),
        },
        "control" => {
            let smc = writable_smc(&options)?;
            let simulate = options.simulate;
            let plan = options
                .plan
                .ok_or("control needs --preset, --curve or --rpm")?;
            control::run(smc, !simulate, plan).map(|()| String::new())
        }
        "restore" => {
            let wait = |duration| {
                std::thread::sleep(duration);
                false
            };
            FanDriver::new(
                writable_smc(&options)?,
                UnlockTiming::HARDWARE,
                Box::new(wait),
            )
            .restore_automatic()
            .map_err(|e| e.to_string())?;
            Ok("fans handed back to macOS\n".into())
        }
        other => Err(format!("unknown command {other}")),
    }
}

fn main() -> ExitCode {
    match parse(std::env::args().skip(1)).and_then(run) {
        Ok(output) => {
            // A closed pipe is not worth a panic.
            let _ = std::io::stdout().write_all(output.as_bytes());
            ExitCode::SUCCESS
        }
        Err(error) => {
            let _ = writeln!(std::io::stderr(), "mor-fanbar: {error}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parse_line(line: &str) -> Result<Options, String> {
        parse(line.split_whitespace().map(String::from))
    }

    #[test]
    fn writes_need_the_explicit_flag() {
        for command in ["control --preset silent", "restore"] {
            let error = writable_smc(&parse_line(command).unwrap()).err().unwrap();
            assert!(error.contains("--enable-fan-writes"), "{error}");
        }
    }

    #[test]
    fn rejects_bad_arguments() {
        for line in [
            "status --enable-fan-writes",
            "control --enable-fan-writes --simulate --rpm 1",
            "control --rpm 0",
            "control --rpm NaN",
            "control --rpm",
            "control --preset nope",
            "control --rpm 1 --preset silent",
            "status extra",
        ] {
            assert!(parse_line(line).is_err(), "{line}");
        }
    }

    #[test]
    fn fanless_macs_get_a_clean_status() {
        let text = status_text(&Temperatures::default(), &[]);
        assert!(text.contains("none in this Mac"));
        let json = status_json(
            &Temperatures {
                cpu: Some(41.25),
                ..Default::default()
            },
            &[],
        );
        assert!(json.contains("\"cpu\":41.2") && json.contains("\"fans\":[]"));
    }
}
