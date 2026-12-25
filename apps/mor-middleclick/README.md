# mor-middleclick

Click or tap the trackpad with three fingers to middle click: close tabs, open links in the
background, paste in terminals. A Rust port of
[MiddleClick](https://github.com/artginzburg/MiddleClick).

**Status:** early. See [what was tested](#what-was-tested).

## Build and run

```sh
./bundle.sh      # builds "MOR MiddleClick.app" and prints where it is
```

Move the app to Applications and open it. Quit the original MiddleClick first: with both running,
a tap clicks twice.

```sh
cargo run -p mor-middleclick -- --dry-run 10   # watch touches for 10 s, change nothing
```

## Permission

The app needs **Accessibility** access to change and post mouse clicks, and asks for it at the
first start. It takes effect without a restart. The app looks only at finger positions and at left
and right button events. It has no network access code and stores only its settings.

## Settings

The menu bar item has tap to click, the number of fingers (2 to 5), more fingers, ignored apps and
launch at login. Drag the icon off the menu bar while holding Command to hide it; open the app
again to bring it back.

The rest is set in Terminal and read when the app starts:

```sh
defaults write dev.mor.middleclick fingers 4             # 2 to 10, default 3
defaults write dev.mor.middleclick maxDistanceDelta 0.03 # travel of a tap, default 0.05
defaults write dev.mor.middleclick maxTimeDelta 150      # length of a tap in ms, default 300
```

The keys are the same as in the original, so its settings can be copied:

```sh
defaults export art.ginzburg.MiddleClick - | defaults import dev.mor.middleclick -
```

## Differences from the original

- Nothing polls. The original checks its permission every 5 seconds; this port listens for the
  system's announcement, and checks again when the menu opens.
- The app in front is looked up when it changes, not for every touch frame.
- The event tap is turned on again if macOS disables it for being slow.
- A press that became a middle press always gets a middle release, even if the front app changed.
- Touches are only read while the app has its permission.
- Fingers are picked in a submenu, not with plus and minus buttons, and the icon is a system symbol.
- Not included: migration from versions 1 and 2, macOS 12 and older, the original's icon.

Three Finger Drag and "Look up" with a three-finger tap conflict with this app, as they do with the
original. The app warns about both.

## What was tested

Unit tests cover the gesture logic. On an Apple silicon Mac with macOS 27, a dry run received touch
frames from the built-in trackpad, and `cargo test -p mor-middleclick -- --ignored` restarted the
trackpad connection. Not tested yet: real middle clicks, waking from sleep, connecting a Magic Mouse
or trackpad, and fast user switching.

## Credit and license

MiddleClick was created by Clément Beffa, fixed by Alex Galonsky and Carlos E. Hernandez, revived by
Pascâl Hartmann and is maintained by Arthur Ginzburg. This port is a derived work under the same
license, [GPL-3.0](../../LICENSE).
