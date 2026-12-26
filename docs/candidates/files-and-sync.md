# Files and sync

Transfers usually wait on the network or disk, so language matters less than protocol.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Blip](#blip) | contribute | medium | small |
| [LocalSend](#localsend) | skip | medium | small |
| [rclone](#rclone) | skip | not realistic | small |
| [Syncthing](#syncthing) | skip | large | moderate |
| [restic](#restic) | contribute | large | small |
| [rsync](#rsync) | contribute | medium | small |
| [qBittorrent](#qbittorrent) | contribute | medium | small |
| [Cyberduck](#cyberduck) | rebuild | medium | big |
| [Keka](#keka) | rebuild | small | small |
| [dupeGuru](#dupeguru) | contribute | medium | moderate |

## Blip

Send files between devices.

- **Built with:** Swift and SwiftUI on macOS
- **Licence:** proprietary, with a free non-commercial plan
- **Source available:** no
- **Rust alternative:** [sendme](https://github.com/n0-computer/sendme) (Apache-2.0) on [iroh](https://github.com/n0-computer/iroh), and [dashbeam](https://github.com/tonyantony300/dashbeam) (AGPL-3.0)
- **Feasibility:** medium
- **Expected gain:** small; already native, and the network sets the speed
- **Verdict:** contribute. DashBeam already offers a desktop app.

## LocalSend

Send files on a local network.

- **Built with:** Dart, Flutter
- **Licence:** Apache-2.0
- **Source available:** yes, [localsend/localsend](https://github.com/localsend/localsend)
- **Rust alternative:** [dashbeam](https://github.com/tonyantony300/dashbeam) (AGPL-3.0)
- **Feasibility:** medium
- **Expected gain:** small; Flutter is compiled, and the network sets the speed
- **Verdict:** skip. A well-loved open source app with an open protocol.

## rclone

Sync with cloud storage.

- **Built with:** Go
- **Licence:** MIT
- **Source available:** yes, [rclone/rclone](https://github.com/rclone/rclone)
- **Rust alternative:** [OpenDAL](https://github.com/apache/opendal) (Apache-2.0) is a Rust storage library, not a replacement tool
- **Feasibility:** not realistic
- **Expected gain:** small; waits on the network
- **Verdict:** skip. Dozens of storage backends would have to be maintained.

## Syncthing

Continuous folder sync.

- **Built with:** Go
- **Licence:** MPL-2.0
- **Source available:** yes, [syncthing/syncthing](https://github.com/syncthing/syncthing)
- **Rust alternative:** no complete Rust implementation found
- **Feasibility:** large
- **Expected gain:** moderate; long-running indexing could use less memory, unmeasured
- **Verdict:** skip. Protocol errors can lose files. Not a starter project.

## restic

Encrypted backups.

- **Built with:** Go
- **Licence:** BSD-2-Clause
- **Source available:** yes, [restic/restic](https://github.com/restic/restic)
- **Rust alternative:** [rustic](https://github.com/rustic-rs/rustic) (Apache-2.0 and MIT)
- **Feasibility:** large
- **Expected gain:** small; compiled already
- **Verdict:** contribute. rustic uses the restic repository format.

## rsync

File copy and sync.

- **Built with:** C
- **Licence:** GPL-3.0-or-later
- **Source available:** yes, [RsyncProject/rsync](https://github.com/RsyncProject/rsync)
- **Rust alternative:** [rsync](https://github.com/oferchen/rsync) (GPL-3.0) is an early Rust version
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** contribute. The benefit is memory safety. Test on spare data only.

## qBittorrent

BitTorrent client.

- **Built with:** C++, Qt
- **Licence:** GPL-2.0-or-later source, GPL-3.0-or-later builds
- **Source available:** yes, [qbittorrent/qBittorrent](https://github.com/qbittorrent/qBittorrent)
- **Rust alternative:** [rqbit](https://github.com/ikatson/rqbit) (Apache-2.0)
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** contribute. rqbit supplies the engine and could use a native Mac interface.

## Cyberduck

SFTP, WebDAV and cloud storage browser.

- **Built with:** Java
- **Licence:** GPL-3.0
- **Source available:** yes, [iterate-ch/cyberduck](https://github.com/iterate-ch/cyberduck)
- **Rust alternative:** [termscp](https://github.com/veeso/termscp) (MIT) works in the terminal
- **Feasibility:** medium
- **Expected gain:** big; no Java runtime
- **Verdict:** rebuild. No mature graphical Rust client was found. termscp and OpenDAL show that the protocol work is available.

## Keka

File archiver.

- **Built with:** macOS app; the repository holds no app source
- **Licence:** proprietary (unverified)
- **Source available:** no, [aonez/Keka](https://github.com/aonez/Keka) is not the source
- **Rust alternative:** [ouch](https://github.com/ouch-org/ouch) (MIT) covers the command line
- **Feasibility:** small
- **Expected gain:** small; compression libraries are already native
- **Verdict:** rebuild. A small drop window on top of Rust archive libraries.

## dupeGuru

Duplicate file finder.

- **Built with:** Python
- **Licence:** GPL-3.0
- **Source available:** yes, [arsenetar/dupeguru](https://github.com/arsenetar/dupeguru)
- **Rust alternative:** [Czkawka](https://github.com/qarmin/czkawka) (MIT code)
- **Feasibility:** medium
- **Expected gain:** moderate; hashing and comparison run in parallel native code
- **Verdict:** contribute. Czkawka already does this and more.
