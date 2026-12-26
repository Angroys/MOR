# Candidates

A catalogue of 101 Mac apps and command line tools, checked on 25 and 26 December 2026, with advice on whether to rebuild each one in Rust.

The short answer: 25 are worth rebuilding, 51 are better served by using or helping an existing Rust or Blood project (or a project already moving to Rust), and 25 should be left alone.

## Summary

| Domain | Entries | Rebuild | Contribute | Skip |
| --- | ---: | ---: | ---: | ---: |
| [Browsers](browsers.md) | 4 | 1 | 3 | 0 |
| [Developer tools](developer-tools.md) | 13 | 1 | 11 | 1 |
| [Notes and writing](notes-and-writing.md) | 8 | 2 | 4 | 2 |
| [Calendar and tasks](calendar-and-tasks.md) | 5 | 3 | 1 | 1 |
| [Communication](communication.md) | 7 | 0 | 3 | 4 |
| [Media and audio](media-and-audio.md) | 8 | 1 | 2 | 5 |
| [Files and sync](files-and-sync.md) | 10 | 2 | 5 | 3 |
| [Menu bar and desktop utilities](menu-bar-utilities.md) | 10 | 5 | 4 | 1 |
| [System and hardware](system-and-hardware.md) | 6 | 2 | 2 | 2 |
| [Input devices](input-devices.md) | 8 | 3 | 3 | 2 |
| [Networking and remote access](networking-and-remote-access.md) | 6 | 1 | 4 | 1 |
| [Security and encryption](security-and-encryption.md) | 8 | 2 | 4 | 2 |
| [Design and 3D](design-and-3d.md) | 8 | 2 | 5 | 1 |
| **Total** | **101** | **25** | **51** | **25** |

Already started in this repository: [Zen](browsers.md#zen), [FullscreenKeeper](menu-bar-utilities.md#fullscreenkeeper), [DockFlow](menu-bar-utilities.md#dockflow), [FanBar](system-and-hardware.md#fanbar), [usbfluxd](system-and-hardware.md#usbfluxd), [MiddleClick](input-devices.md#middleclick), [git-crypt](security-and-encryption.md#git-crypt).

## Best next targets

These are not started yet. The order weighs expected gain, size, licence and the lack of a good Rust alternative.

1. [GitHub Desktop](developer-tools.md#github-desktop): Electron, MIT licence, clear scope, and no mature open equivalent in Rust.
2. [Obsidian](notes-and-writing.md#obsidian): Electron, and its notes are plain Markdown files that another app can open.
3. [Notion Calendar](calendar-and-tasks.md#notion-calendar): Electron, and calendars can be read through open or documented interfaces.
4. [MarkText](notes-and-writing.md#marktext): Electron, MIT licence, and its editor could be reused in a notes app.
5. [Super Productivity](calendar-and-tasks.md#super-productivity): Electron, MIT licence, and data stays on the device.
6. [Cyberduck](files-and-sync.md#cyberduck): removes a Java runtime, and the protocol libraries exist.
7. [Linear](calendar-and-tasks.md#linear): Electron with a public API, once the terms are checked.
8. [Stats](menu-bar-utilities.md#stats): runs all day, and a Rust sensor library exists.
9. [SoundSource](media-and-audio.md#soundsource): no mature open Rust mixer exists, though the efficiency gain is small.
10. [Rectangle](menu-bar-utilities.md#rectangle): small, MIT licence, and useful window code for other apps.

## How to read an entry

- **Verdict**
  - *Rebuild*: worth writing here. For a closed source app this means an original program with its own name, icon and design, not a copy.
  - *Contribute*: a Rust or Blood project already does the job, or the app itself is moving to Rust. Use it or help it.
  - *Skip*: too large, too little to gain, or restricted by a service's terms.
- **Feasibility** is the effort for a useful first version, not for every feature: *small*, *medium*, *large* or *not realistic*.
- **Expected gain** is a judgement about memory, processor use and start-up time: *big*, *moderate*, *small* or *none*. Nothing here was benchmarked. Measure the original before claiming an improvement.

## Where gains come from

- Replacing Electron is usually a big gain, because each Electron app carries its own copy of Chromium and Node.js.
- Replacing a Java or Python runtime can help start-up and memory, mostly for short commands and small apps.
- Moving Swift, Objective-C, C or C++ to Rust is usually a small gain or none. The reasons to do it are memory safety, maintenance or having an open version.
- A Rust app that opens a web view still pays for that web view. On macOS it can at least share the system's WebKit.

## Licences

This is a practical summary, not legal advice.

- Translating GPL code into Rust produces a derived work, so **the result is GPL code too**. The same idea applies to AGPL, LGPL and MPL code under their own terms.
- To choose a different licence, write from public documentation and observed behaviour without reading or copying the original source.
- Names, icons and artwork are protected separately from code. Use your own.
- "Source available" licences, such as Fair Source or Commons Clause, are not open source. Do not copy from them.
- An online service can limit third-party clients even when writing one is technically easy. Entries note this where the terms were read.

## Method

- Main language, licence, archive status and latest push came from the GitHub or GitLab API. GitHub's licence detection was checked against the licence file where it reported no clear answer.
- "Electron" was confirmed from the project's package file for open source apps. For closed apps it came from the contents of the released Mac app where one was available, or otherwise from public lists of Electron apps.
- Each linked Rust alternative was confirmed to exist. Unless an entry says otherwise, it was not archived and had been updated during 2026. The alternatives were **not** installed, tested or security reviewed.
- Many alternatives are only months old. Star counts were not used as proof of quality, because they are easy to inflate.
- Searches also returned repositories created in December 2026 that carry the names of well-known commercial products and have no clear licence. They were left out, and should not be downloaded.
- "None found" or "none verified" means a search did not turn one up. It does not prove that none exists.
- Anything that could not be confirmed is marked *unverified* in its entry.
