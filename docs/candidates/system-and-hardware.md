# System and hardware

Tools that write to power or fan hardware can cause harm. Reading sensors is a safe first step; writing needs limits and a safe fallback.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [FanBar](#fanbar) | rebuild | medium | small |
| [AlDente](#aldente) | skip | medium | small |
| [MonitorControl](#monitorcontrol) | skip | medium | small |
| [htop](#htop) | contribute | small | none |
| [Pearcleaner](#pearcleaner) | contribute | medium | small |
| [usbfluxd](#usbfluxd) | rebuild | small | none |

## FanBar

Fan control and temperatures in the menu bar.

- **Built with:** Swift
- **Licence:** GPL-3.0
- **Source available:** yes, [helson-lin/FanBar](https://github.com/helson-lin/FanBar)
- **Rust alternative:** [MacFanControl](https://github.com/raminsharifi/MacFanControl) (MIT, terminal), [fan-control](https://github.com/sm-yjr/fan-control) (GPL-3.0, GPUI)
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** rebuild. Several unrelated projects use this name. A port of this one is GPL-3.0. Always return control to macOS on exit or crash.
- **In this repository:** started in [`apps/mor-fanbar`](../../apps/mor-fanbar)

## AlDente

Limits battery charge.

- **Built with:** Swift
- **Licence:** proprietary licence text
- **Source available:** partly, [the repository](https://github.com/AppHouseKitchen/AlDente-Battery_Care_and_Monitoring) holds Swift code under a non-open licence
- **Rust alternative:** [chargelimit](https://github.com/Shadrous/chargelimit) (MIT) is a tiny experiment
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** skip. macOS 26.4 added a [Charge Limit](https://support.apple.com/102338) from 80% to 100% on Apple silicon. Only lower limits and extras remain.

## MonitorControl

Brightness and volume for external displays.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [MonitorControl/MonitorControl](https://github.com/MonitorControl/MonitorControl)
- **Rust alternative:** [display-switch](https://github.com/haimgel/display-switch) (MIT) uses the same display channel for input switching
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** skip. Works well. Display quirks are the hard part.

## htop

Process viewer.

- **Built with:** C
- **Licence:** GPL-2.0
- **Source available:** yes, [htop-dev/htop](https://github.com/htop-dev/htop)
- **Rust alternative:** [bottom](https://github.com/ClementTsang/bottom) (MIT)
- **Feasibility:** small
- **Expected gain:** none; already C
- **Verdict:** contribute. Use bottom, or macmon for Apple silicon sensors.

## Pearcleaner

App uninstaller.

- **Built with:** Swift
- **Licence:** Apache-2.0 with Commons Clause, so source available rather than open source
- **Source available:** yes, [alienator88/Pearcleaner](https://github.com/alienator88/Pearcleaner)
- **Rust alternative:** [MangoDisk](https://github.com/harry0703/MangoDisk) (GPL-3.0)
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** contribute. Pearcleaner's Commons Clause bars selling, so avoid copying its code.

## usbfluxd

Makes iOS devices on another computer appear local.

- **Built with:** C with an Objective-C interface
- **Licence:** GPL-2.0 or GPL-3.0
- **Source available:** yes, [corellium/usbfluxd](https://github.com/corellium/usbfluxd)
- **Rust alternative:** [netmuxd](https://github.com/jkcoxson/netmuxd) (LGPL-2.1) and [rusbmux](https://github.com/abdubanna/rusbmux) (Apache-2.0) replace usbmuxd, a related job
- **Feasibility:** small
- **Expected gain:** none; small C daemon that mostly forwards data
- **Verdict:** rebuild. Last upstream push was May 2024, so maintenance and memory safety are the reasons. A translation stays under GPL-2.0 or GPL-3.0.
- **In this repository:** started in [`apps/mor-usbfluxd`](../../apps/mor-usbfluxd)
