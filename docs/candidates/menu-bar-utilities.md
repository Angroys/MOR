# Menu bar and desktop utilities

Small apps that run all day. They are quick to rebuild, but most are already native, so expect modest savings.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [FullscreenKeeper](#fullscreenkeeper) | rebuild | small | none |
| [DockFlow](#dockflow) | rebuild | small | small |
| [Stats](#stats) | rebuild | medium | moderate |
| [Ice](#ice) | skip | medium | small |
| [Maccy](#maccy) | contribute | small | small |
| [KeepingYouAwake](#keepingyouawake) | rebuild | small | none |
| [Raycast](#raycast) | contribute | large | moderate |
| [Rectangle](#rectangle) | rebuild | small | small |
| [AeroSpace](#aerospace) | contribute | medium | small |
| [AltTab](#alttab) | contribute | medium | small |

## FullscreenKeeper

Reopens apps in full screen if they were quit in full screen.

- **Built with:** Objective-C and Swift
- **Licence:** MIT
- **Source available:** yes, [fratayaydn/fullscreenkeeper](https://github.com/fratayaydn/fullscreenkeeper)
- **Rust alternative:** none found
- **Feasibility:** small
- **Expected gain:** none; the original is native and does not poll
- **Verdict:** rebuild. A good, small first port. Expect equal, not better, efficiency.
- **In this repository:** started in [`apps/mor-fullscreenkeeper`](../../apps/mor-fullscreenkeeper)

## DockFlow

Saves and switches Dock layouts.

- **Built with:** Swift and SwiftUI
- **Licence:** proprietary
- **Source available:** no, [the public repository](https://github.com/AppitStudio/dock-flow-updates) only serves updates
- **Rust alternative:** none found for macOS
- **Feasibility:** small
- **Expected gain:** small; already native code
- **Verdict:** rebuild. Must be an original program with its own name. Unrelated open source apps share the name, for example [DockFlow](https://github.com/sina-parsania/DockFlow) (MIT); code taken from one keeps its licence.
- **In this repository:** started in [`apps/mor-dock`](../../apps/mor-dock)

## Stats

System monitor in the menu bar.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [exelban/stats](https://github.com/exelban/stats)
- **Rust alternative:** [macmon](https://github.com/vladkens/macmon) (MIT, terminal and library), [better-resource-monitor](https://github.com/alexx855/better-resource-monitor) (MIT, Tauri)
- **Feasibility:** medium
- **Expected gain:** moderate; it samples all day, so cheaper sampling could matter, unmeasured
- **Verdict:** rebuild. macmon is also a Rust library for Apple silicon sensors. Measure Stats first.

## Ice

Hides and arranges menu bar icons.

- **Built with:** Swift
- **Licence:** GPL-3.0
- **Source available:** yes, [jordanbaird/Ice](https://github.com/jordanbaird/Ice)
- **Rust alternative:** only very new, tiny Rust projects found
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** skip. Depends on system behaviour that changes between macOS versions.

## Maccy

Clipboard history.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [p0deje/Maccy](https://github.com/p0deje/Maccy)
- **Rust alternative:** [clippi](https://github.com/Ruszero01/clippi) (MIT) and [tiez-clipboard](https://github.com/jimuzhe/tiez-clipboard) (GPL-3.0), both 2026
- **Feasibility:** small
- **Expected gain:** small; already native code
- **Verdict:** contribute. Clippi is Rust and GPUI.

## KeepingYouAwake

Stops the Mac from sleeping.

- **Built with:** Objective-C
- **Licence:** MIT
- **Source available:** yes, [newmarcel/KeepingYouAwake](https://github.com/newmarcel/KeepingYouAwake)
- **Rust alternative:** only tiny projects found
- **Feasibility:** small
- **Expected gain:** none; one system call and an icon
- **Verdict:** rebuild. A few hundred lines, useful as a template for other menu bar apps.

## Raycast

Launcher with extensions.

- **Built with:** Swift, React in system WebKit, Node.js and some Rust
- **Licence:** proprietary; extensions are MIT
- **Source available:** only the [extensions](https://github.com/raycast/extensions)
- **Rust alternative:** [look](https://github.com/kunkka19xx/look) (GPL-3.0), [Verve](https://github.com/ParthJadhav/Verve) (AGPL-3.0)
- **Feasibility:** large
- **Expected gain:** moderate; would remove the Node.js process and web views
- **Verdict:** contribute. Raycast describes its [stack](https://www.raycast.com/blog/a-technical-deep-dive-into-the-new-raycast) itself.

## Rectangle

Window snapping.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [rxhanson/Rectangle](https://github.com/rxhanson/Rectangle)
- **Rust alternative:** tiling managers instead: [rift](https://github.com/acsandmann/rift) (Apache-2.0), [paneru](https://github.com/karinushka/paneru) (MIT), [glide](https://github.com/tmandry/glide) (Apache-2.0)
- **Feasibility:** small
- **Expected gain:** small; already native code
- **Verdict:** rebuild. Simple snapping is separate from tiling, and is a small job on the Accessibility API.

## AeroSpace

Tiling window manager.

- **Built with:** Swift
- **Licence:** MIT
- **Source available:** yes, [nikitabobko/AeroSpace](https://github.com/nikitabobko/AeroSpace)
- **Rust alternative:** [rift](https://github.com/acsandmann/rift), [paneru](https://github.com/karinushka/paneru), [glide](https://github.com/tmandry/glide)
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** contribute. Three active Rust projects exist.

## AltTab

Windows-style window switcher.

- **Built with:** Swift
- **Licence:** GPL-3.0
- **Source available:** yes, [lwouis/alt-tab-macos](https://github.com/lwouis/alt-tab-macos)
- **Rust alternative:** [oh-my-tab](https://github.com/eacryo/oh-my-tab) (MIT)
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** contribute. oh-my-tab is small and active.
