# Notes and writing

Several popular apps here run on Electron and store plain files, which makes compatible native apps practical.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Obsidian](#obsidian) | rebuild | medium | big |
| [Joplin](#joplin) | skip | large | big |
| [Logseq](#logseq) | skip | large | big |
| [MarkText](#marktext) | rebuild | medium | big |
| [AppFlowy](#appflowy) | contribute | large | small |
| [LibreOffice](#libreoffice) | contribute | not realistic | moderate |
| [Zotero](#zotero) | contribute | large | moderate |
| [LanguageTool](#languagetool) | contribute | large | big |

## Obsidian

Markdown knowledge base on local files.

- **Built with:** TypeScript, Electron
- **Licence:** proprietary
- **Source available:** no, only the plugin API and some tools are public
- **Rust alternative:** [mono](https://github.com/koruworks/mono) (MPL-2.0) is young. [markdown-oxide](https://github.com/Feel-ix-343/markdown-oxide) (Apache-2.0) offers vault features inside editors
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. An original app that opens the same Markdown folders. Existing Obsidian plugins would not run.

## Joplin

Notes with sync and encryption.

- **Built with:** TypeScript, Electron 42
- **Licence:** AGPL-3.0-or-later for most directories
- **Source available:** yes, [laurent22/joplin](https://github.com/laurent22/joplin)
- **Rust alternative:** none verified
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** skip. A Markdown app built for Obsidian-style folders would serve most of the same need.

## Logseq

Outliner and knowledge graph.

- **Built with:** Clojure, Electron 42
- **Licence:** AGPL-3.0
- **Source available:** yes, [logseq/logseq](https://github.com/logseq/logseq)
- **Rust alternative:** none verified
- **Feasibility:** large
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** skip. The block editor and database are a large job. Revisit after a simpler notes app works.

## MarkText

Markdown editor.

- **Built with:** TypeScript, Electron 45
- **Licence:** MIT
- **Source available:** yes, [marktext/marktext](https://github.com/marktext/marktext)
- **Rust alternative:** none verified as a mature equivalent
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. A focused single-window editor is a good first step towards a notes app, and could share its code.

## AppFlowy

Notion-style workspace.

- **Built with:** Dart (Flutter) interface, Rust core
- **Licence:** AGPL-3.0
- **Source available:** yes, [AppFlowy-IO/AppFlowy](https://github.com/AppFlowy-IO/AppFlowy)
- **Rust alternative:** it already has a Rust core
- **Feasibility:** large
- **Expected gain:** small; no Chromium to remove
- **Verdict:** contribute. Contribute upstream.

## LibreOffice

Office suite.

- **Built with:** C++, some Java and Python
- **Licence:** MPL-2.0 for its own files; GitHub shows GPL-3.0 because of a bundled licence text
- **Source available:** yes, read-only mirror [LibreOffice/core](https://github.com/LibreOffice/core)
- **Rust alternative:** [IronCalc](https://github.com/ironcalc/IronCalc) (Apache-2.0, spreadsheets) and [ElyOffice](https://github.com/ELY-Open-Source/ElyOffice) (MIT, started October 2026)
- **Feasibility:** not realistic
- **Expected gain:** moderate; a smaller app could start faster, but only by dropping features
- **Verdict:** contribute. Decades of file format work cannot be repeated. IronCalc is the most established Rust piece.

## Zotero

Reference manager.

- **Built with:** JavaScript on Firefox's platform
- **Licence:** AGPL-3.0
- **Source available:** yes, [zotero/zotero](https://github.com/zotero/zotero)
- **Rust alternative:** [zinc](https://github.com/ABorakati/zinc) (Apache-2.0), started November 2026
- **Feasibility:** large
- **Expected gain:** moderate; removes a full browser platform
- **Verdict:** contribute. Zinc aims at Zotero compatibility and is early.

## LanguageTool

Grammar checker.

- **Built with:** Java
- **Licence:** LGPL-2.1
- **Source available:** yes, [languagetool-org/languagetool](https://github.com/languagetool-org/languagetool)
- **Rust alternative:** [Harper](https://github.com/Automattic/harper) (Apache-2.0)
- **Feasibility:** large
- **Expected gain:** big; no Java runtime or local server for basic checks
- **Verdict:** contribute. Harper supports fewer languages than LanguageTool.
