# MOR: popular open source tools rebuilt in Blood

MOR rebuilds popular open source tools, such as HTTPie, git-crypt and usbfluxd, in the
[Blood programming language](https://github.com/anomalyco/blood). The goal is the same behavior with less memory and
processor time. Each tool is a separate program in its own repository, so you can take one without the rest. An app
stays only if it is lighter or faster than the original.

> **Experimental.** Blood is pre-alpha and MOR is only days old. Keep the original apps installed, and don't trust MOR
> with real secrets or fan control yet.

[Tools](#tools) · [Quick start](#quick-start) · [Contribute](#contribute) · [Questions](#questions) · [Results](#results)

## Tools

You can get these now:

| Tool | What it does | Original | Status |
| --- | --- | --- | --- |
| [httpie-blood](../../../httpie-blood) | Command line HTTP client | [HTTPie](https://github.com/httpie/cli) | First version |
| [git-crypt-blood](../../../git-crypt-blood) | Encrypts chosen files in a git repository | [git-crypt](https://github.com/AGWA/git-crypt) | First version, no security audit |
| [usbfluxd-blood](../../../usbfluxd-blood) | Shares iOS devices connected to other computers | [usbfluxd](https://github.com/corellium/usbfluxd) | First version, not tried with a real device |
| [zen-browser-blood](../../../zen-browser-blood) | Browser with vertical tabs, workspaces and split view | Inspired by [Zen](https://github.com/zen-browser/desktop), on WebKit | First version |

These are in progress and not published yet:

| Tool | What it does | Original |
| --- | --- | --- |
| yamllint-blood | Checks YAML files | [yamllint](https://github.com/adrienverge/yamllint) |
| pre-commit-blood | Runs local git hooks | [pre-commit](https://github.com/pre-commit/pre-commit) |
| commitlint-blood | Checks commit messages | [commitlint](https://github.com/conventional-changelog/commitlint) |
| git-filter-repo-blood | Rewrites git history | [git-filter-repo](https://github.com/newren/git-filter-repo) |
| nodemon-blood | Restarts a command when files change | [nodemon](https://github.com/remy/nodemon) |
| cookiecutter-blood | Creates projects from templates | [Cookiecutter](https://github.com/cookiecutter/cookiecutter) |
| tldr-blood | Shows short help pages for commands | [tldr Python client](https://github.com/tldr-pages/tldr-python-client) |
| trash-cli-blood | Moves files to a trash folder | [trash-cli](https://github.com/andreafrancia/trash-cli) |
| middleclick-blood | Middle click with a three-finger tap | [MiddleClick](https://github.com/artginzburg/MiddleClick) |
| fanbar-blood | Temperatures and fan speed in the menu bar | [FanBar](https://github.com/helson-lin/FanBar) |
| dockflow-blood | Saves and switches Dock layouts | Original program, inspired by the idea of DockFlow |
| vscode-blood | Code editor, just started | [Code - OSS](https://github.com/microsoft/vscode) |

Rebuilds of Python libraries are also in progress. So far they are prototypes that each do a single task. More command
line and machine learning tools are planned.
[Ask for a tool](../../issues/new/choose) if yours is not here.

**Tried and dropped:** FullscreenKeeper, because the [original](https://github.com/fratayaydn/fullscreenkeeper) uses less
memory.

## Quick start

You need a Mac with Apple silicon, macOS 15 or later, the Xcode Command Line Tools and Blood 0.0.23. Other Blood
versions may not work. There are no ready-made downloads yet, so you build each tool yourself.

Install Blood:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.23
export PATH="$HOME/.blood/bin:$PATH"
```

Build a tool, here [httpie-blood](../../../httpie-blood). Copy its address from the green Code button on its page:

```sh
git clone <address of httpie-blood> httpie-blood
cd httpie-blood
blood pkg fetch
blood build --release -o httpie-blood
./httpie-blood --offline example.org name=pen price:=2.5   # prints the request, sends nothing
```

The build steps differ a little per tool. Each README covers building, use and known limits. To get the tools linked in
[`apps/`](apps) at once:

```sh
git clone --recurse-submodules <address of this repository>
```

## Contribute

Help is welcome, and you don't need to know Blood yet. You can:

- try a tool next to the original and [report any difference](../../issues/new/choose)
- add one item from a tool's "Missing" list
- repeat a measurement on your Mac
- [ask for a tool](../../issues/new/choose), or offer to port one

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to build, test and measure. Changes to a tool go to that tool's own
repository.

## Questions

**Is there an HTTPie alternative written in Blood?**
Yes, [httpie-blood](../../../httpie-blood). It uses the same request syntax and needs no Python. For a
small request it used 3.1 MB of memory, where HTTPie used 52 MB. Blood's TLS has not been audited, so use HTTPie or curl
for passwords and tokens.

**Are these drop-in replacements?**
Not yet. The goal is an exact copy, and a difference from the original counts as a bug unless the README explains it.
Each README lists what is missing. zen-browser-blood is the exception: it is a small browser inspired by Zen, not a copy.

**Why Blood?**
It compiles to native programs without a garbage collector, so a small tool does not have to start Python or Node first.
It is also a young language, and real tools are a good way to find its problems.

**Do they run on Linux or Windows?**
They are only tested on Macs with Apple silicon, and several use macOS features.

**Are the original projects involved?**
No. MOR is independent, and the original projects do not make or endorse it. Each README credits the original authors.

## Results

Every app next to its original. Lower is better. All values were measured on Apple silicon Macs, often while the machine
was busy, so treat times as approximate. Memory is the peak unless the row says otherwise.

| App | Measured | Original | Blood |
| --- | --- | --- | --- |
| httpie-blood | Small GET, formatted and coloured | 0.36 s, 52 MB | 0.008 s, 3.1 MB |
| httpie-blood | 4 MB JSON, formatted and coloured | 7.6 s, 177 MB | 0.16 s, 97 MB |
| git-crypt-blood | Encrypt a 100 MB file | 2.43 s, 19.5 MB | 0.18 s, 12.7 MB |
| git-crypt-blood | Decrypt a 100 MB file | 2.34 s, 3.9 MB | 0.22 s, 3.2 MB |
| usbfluxd-blood | Idle memory | 6.0 MB | 2.2 MB |
| usbfluxd-blood | CPU time for 4,000 device lists | 0.12 to 0.16 s | 0.08 to 0.09 s |
| zen-browser-blood | Memory with the same five web pages, all processes | 1,354 to 1,390 MB (Zen 1.27b) | 393 MB |
| yamllint-blood | One small file | 123 ms, 27 MB | 6 ms, 3 MB |
| yamllint-blood | One 1.9 MB file | 6 to 10 s, 138 to 147 MB | 0.1 s, 85 MB |
| pre-commit-blood | All files, 1,000 files, three hooks | 0.62 s, 42 MB | 0.14 s, 5 MB |
| commitlint-blood | One message | 330 ms, 76 MB | 5 ms, 2.8 MB |
| commitlint-blood | 2,000 commits | 520 ms, 209 MB | 86 ms, 6.9 MB |
| git-filter-repo-blood | Keep one folder, 8,000 commits, without repacking | 1.42 s, 46 MB | 0.95 s, 7 MB |
| nodemon-blood | Start until the command prints | 153 ms | 19 ms |
| nodemon-blood | Idle memory, small folder | 55 MB | 6.3 MB |
| cookiecutter-blood | Small template | 0.31 s, 48.2 MB | under 0.01 s, 2.7 MB |
| cookiecutter-blood | 300 files, 20-step loop in each | 1.93 s, 51.4 MB | 0.05 s, 2.8 MB |
| tldr-blood | Show a page | 52 ms, 28 MiB | 3 ms, 2.5 MiB |
| trash-cli-blood | Put 2,000 files in the trash | 4.2 s | 2.6 s |
| trash-cli-blood | Memory | 25 to 27 MB | 2 to 3 MB |
| middleclick-blood | Memory | Not measured yet | Not measured yet |
| fanbar-blood | Memory | Not measured yet | Not measured yet |
| dockflow-blood | Memory | No original to compare | Not measured yet |
| vscode-blood | Memory | Not measured yet | Not measured yet |

The browser result is not a comparison of equal programs. Zen has many more features, and zen-browser-blood uses the
Mac's WebKit instead of Zen's Firefox engine, which explains part of the gap. Both ran without a window on an Apple M2
Mac with 8 GB.

Blood does not win everywhere. A repeated page update in tldr-blood is slower (0.79 s against 0.68 s), and pre-commit-blood
needs as much memory as pre-commit (176 MB) to set aside 1,280,000 changed lines. For git-filter-repo-blood the memory is
that of the program itself, without git. The app READMEs have the versions, methods and more results.

## License

This repository is under [GPL-3.0](LICENSE). Each app has its own license, which follows the project it is based on. MOR
is not affiliated with any of the original projects.
