# mor-fullscreenkeeper

Quit an app in full screen, and it opens in full screen next time. A Rust port of
[FullscreenKeeper](https://github.com/fratayaydn/fullscreenkeeper).

**Status:** early. See [what was tested](#what-was-tested).

## Build and run

```sh
./bundle.sh      # builds "MOR FullscreenKeeper.app" and prints where it is
```

Move the app to Applications and open it. Quit the original FullscreenKeeper first, so that they do
not both change the same window.

```sh
cargo run -p mor-fullscreenkeeper -- --dry-run 10  # print launches and full-screen Spaces for 10 s
cargo run -p mor-fullscreenkeeper -- --status      # print the settings and remembered apps
```

The menu bar item holds the settings: the two features, the remembered and ignored apps, and launch
at login. Drag the icon off the menu bar while holding Command to hide it; open the app again to
bring it back.

To copy the settings and lists of the original:

```sh
defaults export io.github.fratayaydn.fullscreenkeeper - | defaults import dev.mor.fullscreenkeeper -
```

## Permissions

- **Accessibility**, to see whether a window is in full screen and to put it back. The app asks for
  it at the first start. It does not read window titles or contents.
- **Input Monitoring**, only for **Force fn-F**, to notice the fn key. While fn is held, the app
  receives key presses and checks for F. It stores nothing. macOS may ask to reopen the app after
  this permission is given.

## How it works

The window server reports when a full-screen Space is created or closed. A new Space means that the
app in front is remembered. When a Space closes and the app still has a window, the user left full
screen and the app is forgotten; when the app quit, it stays remembered. A remembered app that opens
is put in full screen through Accessibility, at most five times within 15 seconds, and only while it
is in front.

There are no repeating timers. The Space reports come from a private framework, SkyLight. If they
are not available, the app uses the public notification, which wakes it at every Space switch.

## Differences from the original

- One process instead of a background agent and a settings app. That is simpler, but it uses more
  memory: about 14 MB, where the original's agent uses about 3 MB. Most of it is AppKit and the menu
  bar item, which the original's agent does not have.
- It starts at login as a normal login item, so macOS does not restart it after a crash.
- Not included: the updater, the diagnostic log, cleaning up after the app is moved to the Trash
  (turn off **Launch at login** first), and drag and drop between the app lists.
- An older layout of the settling list in the original's preferences is not converted.

## What was tested

The original's 24 policy tests are ported and pass, with more tests for settings and Spaces. On an
Apple silicon Mac with macOS 27, a dry run listed the existing full-screen Spaces and their apps, and
received app launches and a closed Space.
Not tested yet: everything that needs Accessibility, which includes remembering and restoring an
app, and Force fn-F.

## Credit and license

The design and policy logic are by fratayaydn. MIT license, see [LICENSE](LICENSE).
