# MOR

Everyday apps and tools, rebuilt in [Blood](https://github.com/anomalyco/blood) to use less memory and processor time.

Each app has its own repository and is linked here as a submodule in `apps/`, so you can take one without the rest. An
app stays only if it is lighter or faster than the original.

> **Experimental.** Blood is pre-alpha and MOR is only days old. Keep the original apps installed, and don't trust MOR
> with real secrets or fan control yet.

## Apps

| App | What it does | Based on | Status |
| --- | --- | --- | --- |
| [zen-browser-blood](apps/zen-browser-blood) | Browser with vertical tabs, workspaces and split view | Inspired by [Zen](https://github.com/zen-browser/desktop) | First version |
| [usbfluxd-blood](apps/usbfluxd-blood) | Shares iOS devices connected to other computers | [usbfluxd](https://github.com/corellium/usbfluxd) | First version, not tried with a real device |
| [httpie-blood](apps/httpie-blood) | Command line HTTP client | [HTTPie](https://github.com/httpie/cli) | First version |
| git-crypt-blood | Encrypts chosen files in a git repository | [git-crypt](https://github.com/AGWA/git-crypt) | In progress |
| middleclick-blood | Middle click with a three-finger tap | [MiddleClick](https://github.com/artginzburg/MiddleClick) | In progress |
| fanbar-blood | Temperatures and fan speed in the menu bar | [FanBar](https://github.com/helson-lin/FanBar) | In progress |
| dockflow-blood | Saves and switches Dock layouts | Original program | In progress |

More command line and machine learning tools are being built, and join this list once they pass their tests.

**Tried and dropped:** FullscreenKeeper, because the [original](https://github.com/fratayaydn/fullscreenkeeper) uses less
memory.

## Results

Measured next to the originals on an Apple M4:

| App | Measured | Original | Blood |
| --- | --- | --- | --- |
| usbfluxd-blood | Idle memory | 6.0 MB | 2.2 MB |
| usbfluxd-blood | CPU for 4,000 device lists | 0.12 to 0.16 s | 0.08 to 0.09 s |
| httpie-blood | Small request | 0.15 s, 50 MB | under 0.01 s, 3 MB |
| httpie-blood | 4.8 MB JSON, formatted and coloured | 1.96 s, 175 MB | 0.07 s, 148 MB |

## Get one app, or all of them

Open an app above and clone its repository, or get everything with:

```sh
git clone --recurse-submodules <this repository>
```

You need a Mac with Apple silicon, the Xcode Command Line Tools and Blood 0.0.23. Other Blood versions may not work. Each
app's README covers building, use and known limits.

## Contributing

- Changes go through pull requests, in the app's own repository.
- Show measurements against the original, and say what was not tested.
- Never commit secrets, `.env` files or personal data.

## License

This repository is under [GPL-3.0](LICENSE). Each app has its own license, which follows the project it is based on. MOR
is not affiliated with any of the original projects.
