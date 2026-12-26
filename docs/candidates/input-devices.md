# Input devices

Event taps run on every input event, so correctness and latency matter more than language.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [MiddleClick](#middleclick) | rebuild | small | none |
| [BetterTouchTool](#bettertouchtool) | skip | not realistic | small |
| [Karabiner-Elements](#karabiner-elements) | contribute | large | none |
| [Mac Mouse Fix](#mac-mouse-fix) | skip | medium | small |
| [LinearMouse](#linearmouse) | rebuild | medium | small |
| [Scroll Reverser](#scroll-reverser) | rebuild | small | none |
| [Espanso](#espanso) | contribute | small | none |
| [Deskflow](#deskflow) | contribute | large | small |

## MiddleClick

Three-finger click or tap as a middle click.

- **Built with:** Swift
- **Licence:** GPL-3.0
- **Source available:** yes, [artginzburg/MiddleClick](https://github.com/artginzburg/MiddleClick)
- **Rust alternative:** none found
- **Feasibility:** small
- **Expected gain:** none; already small and native
- **Verdict:** rebuild. Relies on a private Apple framework for touch data. A port stays GPL-3.0.
- **In this repository:** started in [`apps/mor-middleclick`](../../apps/mor-middleclick)

## BetterTouchTool

Gestures, shortcuts and automation.

- **Built with:** Swift and AppKit
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** partial: [kanata](https://github.com/jtroo/kanata) (LGPL-3.0) for keyboards
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** skip. Hundreds of features. Build single gestures as small tools instead.

## Karabiner-Elements

Keyboard remapping.

- **Built with:** C++ with a virtual device driver
- **Licence:** Unlicense
- **Source available:** yes, [pqrs-org/Karabiner-Elements](https://github.com/pqrs-org/Karabiner-Elements)
- **Rust alternative:** [kanata](https://github.com/jtroo/kanata) (LGPL-3.0)
- **Feasibility:** large
- **Expected gain:** none; already native code
- **Verdict:** contribute. On macOS, kanata needs the Karabiner driver installed.

## Mac Mouse Fix

Smooth scrolling and mouse buttons.

- **Built with:** Objective-C, Swift
- **Licence:** custom licence with restrictions
- **Source available:** yes, [noah-nuebling/mac-mouse-fix](https://github.com/noah-nuebling/mac-mouse-fix)
- **Rust alternative:** only projects started this month found
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** skip. Its licence is not a standard open source one. LinearMouse below is a cleaner base.

## LinearMouse

Per-device pointer and scroll settings.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [linearmouse/linearmouse](https://github.com/linearmouse/linearmouse)
- **Rust alternative:** none mature found
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** rebuild. MIT licence. Could share an event tap library with the other input tools, and cover Scroll Reverser.

## Scroll Reverser

Separate scroll direction for mouse and trackpad.

- **Built with:** Objective-C
- **Licence:** Apache-2.0
- **Source available:** yes, [pilotmoon/Scroll-Reverser](https://github.com/pilotmoon/Scroll-Reverser)
- **Rust alternative:** none found
- **Feasibility:** small
- **Expected gain:** none; already native code
- **Verdict:** rebuild. Very small. Best as one setting in a LinearMouse-style tool.

## Espanso

Text expander.

- **Built with:** Rust with C++ parts
- **Licence:** GPL-3.0
- **Source available:** yes, [espanso/espanso](https://github.com/espanso/espanso)
- **Rust alternative:** it is already mostly Rust
- **Feasibility:** small
- **Expected gain:** none; already Rust
- **Verdict:** contribute. Contribute upstream.

## Deskflow

Shares one keyboard and mouse between computers.

- **Built with:** C++, Qt
- **Licence:** GPL-2.0
- **Source available:** yes, [deskflow/deskflow](https://github.com/deskflow/deskflow)
- **Rust alternative:** [Lan Mouse](https://github.com/feschber/lan-mouse) (GPL-3.0), [Oink](https://github.com/oinkvm/oink) (GPL-3.0)
- **Feasibility:** large
- **Expected gain:** small; already native code
- **Verdict:** contribute. Lan Mouse has more contributors. Oink says it does not take pull requests without context. Neither was tested with Deskflow.
