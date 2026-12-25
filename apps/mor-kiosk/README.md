# mor-kiosk

Shows one website full screen on an external display and keeps it there: it reloads the page when it is blank or broken,
stays on the one site, keeps the display awake, and hides while the display is unplugged. The built-in display is never
used.

## Usage

```sh
cargo build --release -p mor-kiosk
mor-kiosk --list-displays                   # hardware IDs for the config
mor-kiosk http://localhost:8080/ --preview  # try it in an ordinary window
mor-kiosk http://localhost:8080/
```

Settings can live in `~/.config/mor-kiosk/config.json`, or any file given with `--config`; the command line wins. See
[examples](examples).

| Key | Meaning |
| --- | --- |
| `url` | The site to show |
| `engine` | `auto` (Chrome if installed, else WebKit), `chrome` or `webkit` |
| `chrome` | Path to the Chrome executable |
| `display` | `vendor`, `model` and `serials` to match; without it, the first external display |
| `inject_script` | JavaScript file run once per page load |
| `health_script` | File with an expression that is true while the page works |
| `screen_saver_on_lid_close` | Start the screen saver when the lid closes, and again when the locked Mac sits idle |

Script paths are relative to the config file. An injected script has full access to the page, so use only your own.
Chrome runs with its own profile in `~/Library/Application Support/MOR Kiosk`. JavaScript dialogs are accepted
automatically in Chrome and shown as sheets in WebKit.

## What differs from the original

- The URL, display, scripts and lid behaviour were compiled in. They are settings now, and the lid behaviour is off by
  default.
- Chrome is controlled over a private pipe instead of a local network port, so no other program can connect to it.
- Chrome is restarted if its window is closed.
- The hidden WebKit window is no longer created when Chrome is used.
- `Info.plist` is embedded in the executable, so no app bundle is needed.
- Not included: the companion screen saver.

As in the original, Chrome keeps its position if the display arrangement changes while it is running.

## Credit

A port of Monitor Kiosk, a personal Swift app by the owner of this repository.
