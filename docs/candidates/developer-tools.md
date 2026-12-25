# Developer tools

The strongest domain for Rust. Many good replacements already exist, so most advice here is to use or improve them.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [GitHub Desktop](#github-desktop) | rebuild | medium | big |
| [T3 Code](#t3-code) | contribute | medium | big |
| [VS Code](#vs-code) | contribute | not realistic | big |
| [iTerm2](#iterm2) | contribute | large | small |
| [tmux](#tmux) | contribute | medium | none |
| [Lazygit](#lazygit) | contribute | medium | small |
| [fzf](#fzf) | contribute | small | small |
| [Homebrew](#homebrew) | contribute | large | moderate |
| [Colima](#colima) | skip | large | small |
| [Postman](#postman) | contribute | medium | big |
| [Bruno](#bruno) | contribute | medium | big |
| [DBeaver](#dbeaver) | contribute | large | big |
| [HTTPie](#httpie) | contribute | small | moderate |

## GitHub Desktop

Simple Git client for GitHub.

- **Built with:** TypeScript, Electron 44
- **Licence:** MIT
- **Source available:** yes, [desktop/desktop](https://github.com/desktop/desktop)
- **Rust alternative:** [GitUI](https://github.com/gitui-org/gitui) (MIT) covers the terminal. [GitButler](https://github.com/gitbutlerapp/gitbutler) is Rust and Tauri, but its Fair Source licence bars competing products until each release turns MIT after two years
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. No mature, openly licensed, native Rust client with the same simple workflow was found. [gitoxide](https://github.com/GitoxideLabs/gitoxide) can supply Git operations.

## T3 Code

Desktop control panel for coding agents such as Claude Code and Codex.

- **Built with:** TypeScript, Electron 44
- **Licence:** MIT
- **Source available:** yes, [pingdotgg/t3code](https://github.com/pingdotgg/t3code)
- **Rust alternative:** [waku](https://github.com/egoist/waku) (GPL-3.0) and [Ghostex](https://github.com/maddada/Ghostex) (MIT) are native Rust, both started in 2026
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both. The agents themselves still use their own memory
- **Verdict:** contribute. Two active native Rust projects already target this. Upstream moves fast, so a clone would lag.

## VS Code

Code editor.

- **Built with:** TypeScript, Electron
- **Licence:** Code - OSS is MIT; the Microsoft build has a product licence
- **Source available:** yes for Code - OSS, [microsoft/vscode](https://github.com/microsoft/vscode)
- **Rust alternative:** [Zed](https://github.com/zed-industries/zed) (GPL-3.0 with Apache-2.0 parts), [Lapce](https://github.com/lapce/lapce) (Apache-2.0), [Helix](https://github.com/helix-editor/helix) (MPL-2.0)
- **Feasibility:** not realistic
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** contribute. Zed and Lapce already do this. Microsoft's [FAQ](https://code.visualstudio.com/docs/supporting/FAQ) says other products may not use its Marketplace.

## iTerm2

Terminal emulator.

- **Built with:** Swift, Objective-C
- **Licence:** GPL-2.0
- **Source available:** yes, [gnachman/iTerm2](https://github.com/gnachman/iTerm2)
- **Rust alternative:** [Alacritty](https://github.com/alacritty/alacritty) (Apache-2.0), [WezTerm](https://github.com/wezterm/wezterm) (MIT), [Warp](https://github.com/warpdotdev/warp) (AGPL-3.0)
- **Feasibility:** large
- **Expected gain:** small; already native code
- **Verdict:** contribute. Several mature Rust terminals exist.

## tmux

Terminal multiplexer.

- **Built with:** C
- **Licence:** ISC
- **Source available:** yes, [tmux/tmux](https://github.com/tmux/tmux)
- **Rust alternative:** [Zellij](https://github.com/zellij-org/zellij) (MIT)
- **Feasibility:** medium
- **Expected gain:** none; tmux is already small C
- **Verdict:** contribute. Use Zellij, or keep tmux.

## Lazygit

Terminal interface for Git.

- **Built with:** Go
- **Licence:** MIT
- **Source available:** yes, [jesseduffield/lazygit](https://github.com/jesseduffield/lazygit)
- **Rust alternative:** [GitUI](https://github.com/gitui-org/gitui) (MIT)
- **Feasibility:** medium
- **Expected gain:** small; Go to Rust mainly removes the garbage collector
- **Verdict:** contribute. GitUI covers the same job.

## fzf

Fuzzy finder.

- **Built with:** Go
- **Licence:** MIT
- **Source available:** yes, [junegunn/fzf](https://github.com/junegunn/fzf)
- **Rust alternative:** [skim](https://github.com/skim-rs/skim) (MIT)
- **Feasibility:** small
- **Expected gain:** small; already fast compiled code
- **Verdict:** contribute. skim is the Rust version.

## Homebrew

Package manager.

- **Built with:** Ruby
- **Licence:** BSD-2-Clause
- **Source available:** yes, [Homebrew/brew](https://github.com/Homebrew/brew)
- **Rust alternative:** [zerobrew](https://github.com/zerobrewhq/zerobrew) (Apache-2.0 and MIT)
- **Feasibility:** large
- **Expected gain:** moderate; start-up and dependency work leave Ruby, but downloads still dominate many installs
- **Verdict:** contribute. zerobrew installs Homebrew packages. Compatibility with every formula is unverified.

## Colima

Container runtime on macOS.

- **Built with:** Go, on top of Lima
- **Licence:** MIT
- **Source available:** yes, [abiosoft/colima](https://github.com/abiosoft/colima)
- **Rust alternative:** [kiri](https://github.com/libracoder/kiri) (Apache-2.0) is Rust, but only started in November 2026
- **Feasibility:** large
- **Expected gain:** small; the Linux virtual machine uses most of the memory, whatever the wrapper is written in
- **Verdict:** skip. Apple's [container](https://github.com/apple/container) (Swift, Apache-2.0) also covers this.

## Postman

API client.

- **Built with:** Electron
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [Yaak](https://github.com/mountain-loop/yaak) (MIT, Rust and TypeScript on Tauri)
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** contribute. Yaak covers the core use.

## Bruno

API client that stores requests as files.

- **Built with:** JavaScript, Electron 43
- **Licence:** MIT
- **Source available:** yes, [usebruno/bruno](https://github.com/usebruno/bruno)
- **Rust alternative:** [Yaak](https://github.com/mountain-loop/yaak) (MIT)
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** contribute. Yaak is the better base than a third client.

## DBeaver

Database client.

- **Built with:** Java, Eclipse
- **Licence:** Apache-2.0
- **Source available:** yes, [dbeaver/dbeaver](https://github.com/dbeaver/dbeaver)
- **Rust alternative:** [dbx](https://github.com/t8y2/dbx) (Apache-2.0), started in April 2026
- **Feasibility:** large
- **Expected gain:** big; a Java runtime and the Eclipse platform are replaced
- **Verdict:** contribute. DBX is young but very active.

## HTTPie

Command line HTTP client.

- **Built with:** Python
- **Licence:** BSD-3-Clause
- **Source available:** yes, [httpie/cli](https://github.com/httpie/cli)
- **Rust alternative:** [xh](https://github.com/ducaale/xh) (MIT)
- **Feasibility:** small
- **Expected gain:** moderate; no Python interpreter to start for each short command
- **Verdict:** contribute. xh already does this with a similar interface. HTTPie's repository was last pushed in December 2024.
