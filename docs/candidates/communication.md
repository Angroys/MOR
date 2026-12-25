# Communication

Large possible gains, but the service decides what a third-party client may do. Read the terms before starting.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Discord](#discord) | skip | large | big |
| [Telegram](#telegram) | contribute | large | small |
| [Slack](#slack) | skip | large | big |
| [WhatsApp](#whatsapp) | skip | large | small |
| [Signal Desktop](#signal-desktop) | skip | large | big |
| [Element](#element) | contribute | large | big |
| [Thunderbird](#thunderbird) | contribute | large | moderate |

## Discord

Voice, video and text chat.

- **Built with:** Electron
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [Serein](https://github.com/ViceVerse-cz/Serein) (Apache-2.0) and [yapfast](https://github.com/yapfast/yapfast) (GPL-3.0), both unofficial and started in autumn 2026
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** skip. Discord's [terms](https://discord.com/terms) bar reverse engineering and unauthorised software that modifies the service. Serein's own README warns that automating normal accounts risks termination.

## Telegram

Messenger.

- **Built with:** Telegram for macOS is Swift; Telegram Desktop is C++ and Qt
- **Licence:** Telegram Desktop is GPL-3.0; the macOS app is GPL-2.0
- **Source available:** yes, [telegram-macos](https://github.com/TelegramMessenger/telegram-macos) and [tdesktop](https://github.com/telegramdesktop/tdesktop)
- **Rust alternative:** [quill](https://github.com/shinycake/quill) (MIT, beta)
- **Feasibility:** large
- **Expected gain:** small; both official apps are already native
- **Verdict:** contribute. Third-party clients are [allowed](https://core.telegram.org/api/terms) with your own api_id, clear labelling and no Telegram logo. A translation of the GPL code would be GPL.

## Slack

Team chat.

- **Built with:** Electron
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** only API libraries and small terminal clients were found
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** skip. No permission for full replacement clients was confirmed. The API terms and the acceptable use policy PDF still need checking.

## WhatsApp

Messenger.

- **Built with:** native macOS app, by its Homebrew description
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [zapfast](https://github.com/crmne/zapfast) (MIT), unofficial
- **Feasibility:** large
- **Expected gain:** small; already native
- **Verdict:** skip. The [terms](https://www.whatsapp.com/legal/terms-of-service) bar reverse engineering and unauthorised software that works like the service.

## Signal Desktop

Private messenger.

- **Built with:** TypeScript, Electron 45, with a Rust protocol library
- **Licence:** AGPL-3.0
- **Source available:** yes, [signalapp/Signal-Desktop](https://github.com/signalapp/Signal-Desktop)
- **Rust alternative:** [libsignal](https://github.com/signalapp/libsignal) (AGPL-3.0) is Rust, but no mature Rust desktop client was verified
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** skip. Security mistakes are costly, and Signal's position on third-party clients is unverified.

## Element

Matrix chat client.

- **Built with:** TypeScript, Electron 45
- **Licence:** AGPL-3.0
- **Source available:** yes, [element-web](https://github.com/element-hq/element-web), which now contains the desktop app
- **Rust alternative:** [Robrix](https://github.com/project-robius/robrix) (MIT) on [matrix-rust-sdk](https://github.com/matrix-org/matrix-rust-sdk) (Apache-2.0)
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** contribute. Matrix is an open protocol, so a client needs no permission. Robrix needs help more than the world needs another client.

## Thunderbird

Email, calendar and contacts.

- **Built with:** JavaScript and C++ on Firefox's platform
- **Licence:** MPL-2.0 (from source file headers)
- **Source available:** yes, [thunderbird/thunderbird-desktop](https://github.com/thunderbird/thunderbird-desktop)
- **Rust alternative:** [Nimbra](https://github.com/nimbra-mail/desktop) (GPL-3.0), started November 2026
- **Feasibility:** large
- **Expected gain:** moderate; removes a browser platform
- **Verdict:** contribute. Email uses open protocols. Nimbra is young but active.
