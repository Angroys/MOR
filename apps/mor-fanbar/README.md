# mor-fanbar

Temperatures and fan speed in the macOS menu bar, plus a guarded command line fan
controller. A Rust port of the core of [FanBar](https://github.com/helson-lin/FanBar).

```sh
cargo build --release -p mor-fanbar
mor-fanbar                          # menu bar item, read only
mor-fanbar status [--json]          # print once, read only
mor-fanbar sensors                  # every sensor, unfiltered
mor-fanbar curve --preset balanced  # what a curve would do, read only
mor-fanbar control --simulate --preset balanced   # try control on a made-up SMC
```

Macs without fans show temperatures only.

## Fan control

**Warning: this uses an undocumented Apple interface and can damage your Mac. It has only
been tested against a simulated SMC, never on real hardware.** Quit other fan tools first.

```sh
sudo mor-fanbar control --enable-fan-writes --preset silent
sudo mor-fanbar control --enable-fan-writes --curve 45:0,60:30,85:100
sudo mor-fanbar control --enable-fan-writes --rpm 3000
sudo mor-fanbar restore --enable-fan-writes
```

- Targets are clamped to the minimum and maximum that the SMC reports for each fan.
- The fans go back to macOS on Ctrl-C, Ctrl-Z, other termination signals, any error, before
  sleep, after about 30 seconds without a temperature, and if something else takes them.
- After `kill -9` or a crash of the process itself nothing can do that: run `restore`.

## Differences from FanBar

- 0 % means the fan's minimum speed. FanBar stops the fan.
- Any SMC error ends control. FanBar retries.
- Control runs in a terminal as root instead of in a privileged helper.
- The menu bar item refreshes every 5 seconds instead of 2, and not while the display sleeps.

Missing: fan control from the menu, the privileged helper, curve editor and saved custom
presets, automatic hand-back timer, charts, history and logs, temperature alerts, memory
and other system monitors, external drive, NVMe SMART and fallback battery temperatures,
Fahrenheit, icon styles, shortcuts, onboarding, compatibility reports, Raycast and widget
extensions, translations, updater, app bundle and open at login.

## Credit

GPL-3.0-only. FanBar is Copyright 2024-2026 Jarin He. The fan mode work by Alexander Goodkind
and the sensor names from Stats by Serhiy Mytrovtsiy are under the MIT license; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
