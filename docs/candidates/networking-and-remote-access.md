# Networking and remote access

Rust is common here already. Network speed usually sets the limit.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [RustDesk](#rustdesk) | contribute | large | none |
| [HopToDesk](#hoptodesk) | skip | large | none |
| [Tailscale](#tailscale) | contribute | large | small |
| [socat](#socat) | rebuild | medium | none |
| [Wireshark](#wireshark) | contribute | not realistic | small |
| [mitmproxy](#mitmproxy) | contribute | large | small |

## RustDesk

Remote desktop.

- **Built with:** Rust with a Flutter interface
- **Licence:** AGPL-3.0
- **Source available:** yes, [rustdesk/rustdesk](https://github.com/rustdesk/rustdesk)
- **Rust alternative:** it is already Rust
- **Feasibility:** large
- **Expected gain:** none; already Rust
- **Verdict:** contribute. Contribute upstream.

## HopToDesk

Remote desktop.

- **Built with:** Rust, some Dart
- **Licence:** AGPL-3.0
- **Source available:** yes, [hoptodesk/hoptodesk](https://gitlab.com/hoptodesk/hoptodesk) on GitLab
- **Rust alternative:** it is already Rust; RustDesk does the same job
- **Feasibility:** large
- **Expected gain:** none; already Rust
- **Verdict:** skip. It builds on several RustDesk library forks. Put effort into RustDesk, the larger project.

## Tailscale

Mesh VPN on WireGuard.

- **Built with:** Go, with a Swift Mac app
- **Licence:** BSD-3-Clause for the core; the Mac interface is closed
- **Source available:** yes for the core, [tailscale/tailscale](https://github.com/tailscale/tailscale)
- **Rust alternative:** [tailscale-rs](https://github.com/tailscale/tailscale-rs) (BSD-3-Clause, official preview), [EasyTier](https://github.com/EasyTier/EasyTier) (LGPL-3.0)
- **Feasibility:** large
- **Expected gain:** small; the network and encryption dominate
- **Verdict:** contribute. Tailscale is writing the Rust version itself and calls it experimental.

## socat

Connects two data streams.

- **Built with:** C
- **Licence:** GPL-2.0-only
- **Source available:** yes, from [dest-unreach.org](http://www.dest-unreach.org/socat/)
- **Rust alternative:** [websocat](https://github.com/vi/websocat) (MIT) covers WebSockets and some of the same uses
- **Feasibility:** medium
- **Expected gain:** none; already small C
- **Verdict:** rebuild. Do the common address types only. A clean implementation from the manual can choose its licence; a translation is GPL-2.0. Two security advisories since 2024 support the safety argument.

## Wireshark

Packet analyser.

- **Built with:** C, Qt
- **Licence:** GPL-2.0
- **Source available:** yes, [wireshark/wireshark](https://github.com/wireshark/wireshark)
- **Rust alternative:** [Sniffnet](https://github.com/GyulyVGC/sniffnet) (Apache-2.0) and [rustnet](https://github.com/domcyrus/rustnet) (Apache-2.0) cover simple monitoring
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** contribute. Thousands of protocol parsers. Sniffnet suits everyday use.

## mitmproxy

Intercepting proxy.

- **Built with:** Python with Rust networking
- **Licence:** MIT
- **Source available:** yes, [mitmproxy/mitmproxy](https://github.com/mitmproxy/mitmproxy)
- **Rust alternative:** [mitmproxy_rs](https://github.com/mitmproxy/mitmproxy_rs) (MIT) is the Rust part
- **Feasibility:** large
- **Expected gain:** small; heavy parts are moving to Rust upstream
- **Verdict:** contribute. Contribute to mitmproxy_rs.
