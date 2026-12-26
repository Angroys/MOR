# Calendar and tasks

Mostly web interfaces in Electron over a documented API. Small native clients are realistic.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Notion Calendar](#notion-calendar) | rebuild | medium | big |
| [Linear](#linear) | rebuild | medium | big |
| [MeetingBar](#meetingbar) | skip | small | small |
| [Super Productivity](#super-productivity) | rebuild | medium | big |
| [Taskwarrior](#taskwarrior) | contribute | small | none |

## Notion Calendar

Calendar for Google, Outlook and iCloud accounts.

- **Built with:** Electron
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** no mature Rust desktop calendar for macOS was found
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. An original calendar on EventKit, Google Calendar and CalDAV. No public Notion Calendar API was found, so do not depend on its service.

## Linear

Issue tracker.

- **Built with:** Electron desktop app
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [tng](https://github.com/tdi/tng) (terminal, Apache-2.0) and [takt](https://github.com/ravmax-rdl/takt) (MIT) are tiny early projects
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. Linear has a public [GraphQL API](https://linear.app/developers/graphql). Its [terms](https://linear.app/terms) forbid reverse engineering and using the service to build a competing product, so keep to a client for Linear and get the terms checked first.

## MeetingBar

Next meeting in the menu bar.

- **Built with:** Swift
- **Licence:** Apache-2.0
- **Source available:** yes, [leits/MeetingBar](https://github.com/leits/MeetingBar)
- **Rust alternative:** [galopen](https://github.com/piro0919/galopen) (MIT) is small
- **Feasibility:** small
- **Expected gain:** small; already native code
- **Verdict:** skip. Better as a feature of a calendar app.

## Super Productivity

To-do list and time tracker.

- **Built with:** TypeScript, Electron 44
- **Licence:** MIT
- **Source available:** yes, [super-productivity/super-productivity](https://github.com/super-productivity/super-productivity)
- **Rust alternative:** none verified
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. Permissive licence and local data make this a clean target.

## Taskwarrior

Command line task manager.

- **Built with:** C++ with a Rust storage core
- **Licence:** MIT
- **Source available:** yes, [GothenburgBitFactory/taskwarrior](https://github.com/GothenburgBitFactory/taskwarrior)
- **Rust alternative:** [TaskChampion](https://github.com/GothenburgBitFactory/taskchampion) (MIT) is that Rust core
- **Feasibility:** small
- **Expected gain:** none; already small and native
- **Verdict:** contribute. Contribute to TaskChampion.
