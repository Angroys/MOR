# mor-usbfluxd

Makes the iOS devices of local and remote `usbmuxd` instances available on one
socket, so remote devices appear to be connected locally. A Rust port of
Corellium's [usbfluxd](https://github.com/corellium/usbfluxd), without the
USBFlux GUI.

## Usage

Take over the system's usbmuxd socket and connect to a remote:

```sh
sudo mor-usbfluxd -f --replace-socket --remote 192.0.2.2:5000
```

`--replace-socket` renames `/var/run/usbmuxd` to `/var/run/usbmuxd.orig` and
listens in its place. The original is put back on exit. If the daemon was
killed with SIGKILL, start it again or run `sudo mor-usbfluxd --restore`.
Programs such as Xcode have to be restarted to notice the change.

Without root, use a separate socket and point clients to it:

```sh
mor-usbfluxd -f --socket /tmp/mux --remote 192.0.2.2
USBMUXD_SOCKET_ADDRESS=UNIX:/tmp/mux idevice_id -l
```

The remote has to expose its usbmuxd socket, for example with
`socat tcp-listen:5000,fork unix-connect:/var/run/usbmuxd`. Remotes that
announce `_remote-mobdev._tcp` are found with mDNS unless `--no-mdns` is given.

```sh
mor-usbfluxctl [--socket PATH] add HOST[:PORT] | del HOST[:PORT]
mor-usbfluxctl [--socket PATH] list [xml] | devices [xml] | listeners
```

## Security

The protocol has no authentication or encryption. Only expose usbmuxd on
networks you trust. As in the original, any local user can use the replaced
system socket, including to add remotes, and mDNS makes the daemon connect to
any host that announces the service; use `--no-mdns` to prevent that.

## Differences from usbfluxd

- Renaming the socket needs `--replace-socket`; all paths can be changed.
- Connecting to remotes does not block other clients. An idle daemon without
  remotes does not wake up periodically.
- Clients, devices, message sizes and buffers are limited. A malformed message
  drops the connection it came from.
- Failed requests are answered with an error instead of leaving clients waiting,
  and one failed request does not disconnect the whole instance.
- The local usbmuxd is reconnected if its connection is lost. Lost remotes
  have to be added again, as in the original, unless mDNS finds them again.
- Several remotes can be added on one host. IPv6 is supported. `mor-usbfluxctl devices` is new, and `list` exits with 0
  on success.
- Device IDs over 24 bits are ignored rather than truncated. This affects
  remote devices of a remote that itself runs usbfluxd.
- mDNS discovery is only implemented for macOS.

## Tests

`cargo test -p mor-usbfluxd` uses mock usbmuxd servers on temporary sockets. It
needs neither root nor devices.

## Credit and license

Derived from usbfluxd, copyright Nikias Bassen, Hector Martin, Paul Sladen,
Martin Szulecki and contributors. Licensed under
[GPL-2.0-only](LICENSE-GPL-2.0) or [GPL-3.0-only](LICENSE-GPL-3.0).
