# Apps rebuilt in Blood

These apps are tested and added. Each one has its own repository with a README that covers building, use and all known
limits. They are first versions, for Macs with Apple silicon, and [Blood](https://github.com/anomalyco/blood) itself is
pre-alpha.

[Back to Mac on Blood](../README.md) · [Results](#results) · [Being built](#being-built) · [Ask for an app](../../../issues/new/choose)

## Developer tools

### [httpie-blood](../../../../httpie-blood)

A command line HTTP client with the request syntax and output of [HTTPie](https://github.com/httpie/cli) 3.2.4.

- **Status:** first version. On 154 command lines, 146 gave the same output, messages and exit code as HTTPie.
- **Missing:** sessions, `--download`, `--output`, `--stream`, `--compress`, `--chunked`, config file, plugins, digest
  authentication, `.netrc`, proxies, client certificates, HTTP/2 and other color styles.
- **Take care:** Blood's TLS has not been audited. Use HTTPie or curl for passwords and tokens.

### [git-crypt-blood](../../../../git-crypt-blood)

Encrypts chosen files in a git repository. It uses the same keys, encrypted files and git attributes as
[git-crypt](https://github.com/AGWA/git-crypt) 0.8.0, so a repository made with either tool opens with the other.

- **Status:** first version.
- **Missing:** files of 4 GiB or more, and Linux. Commands that git-crypt lists but has not built are missing here too.
- **Take care:** it has had no security audit. Use the original for real secrets, and keep a backup of your keys.

## Devices

### [usbfluxd-blood](../../../../usbfluxd-blood)

Shares iOS devices that are connected to other computers through one local socket, like
[usbfluxd](https://github.com/corellium/usbfluxd).

- **Status:** first version, tested with mock devices only.
- **Not tested:** a real iPhone or iPad, the system's own socket, running as root, IPv6 and long-term use.
- **Take care:** the protocol has no encryption or authentication. Use it only on networks you trust.

## Browsers

### [zen-browser-blood](../../../../zen-browser-blood)

A small browser with vertical tabs, workspaces and split view. It is inspired by
[Zen](https://github.com/zen-browser/desktop), but it is not a copy: it uses the Mac's WebKit, and Zen uses the engine of
Firefox.

- **Status:** first version. Don't use it as your main browser.
- **Missing:** downloads, file pickers, page dialogs, camera and microphone, find in page, address suggestions, history,
  bookmarks, site icons, moving tabs by dragging, and an app bundle. Firefox add-ons and Zen mods don't work.

## Results

Lower is better. Times are approximate.

| App | Measured | Original | Blood |
| --- | --- | --- | --- |
| httpie-blood | Small request | 0.15 s, 50 MB | under 0.01 s, 3 MB |
| httpie-blood | 4.8 MB JSON, formatted and colored | 1.96 s, 175 MB | 0.07 s, 148 MB |
| git-crypt-blood | Encrypt a 100 MB file | 2.43 s, 19.5 MB | 0.18 s, 12.7 MB |
| git-crypt-blood | Decrypt a 100 MB file | 2.34 s, 3.9 MB | 0.22 s, 3.2 MB |
| usbfluxd-blood | Idle memory | 6.0 MB | 2.2 MB |
| usbfluxd-blood | Processor time for 4,000 device lists | 0.12 to 0.16 s | 0.08 to 0.09 s |
| usbfluxd-blood | Processor time for 150 MiB sent and returned | 0.35 to 0.47 s | 0.31 to 0.41 s |
| zen-browser-blood | Memory with the same five web pages | 1,354 to 1,390 MB | 393 MB |

- **httpie-blood, git-crypt-blood, usbfluxd-blood:** Apple M4. The transfer speed of usbfluxd-blood is about the same as
  the original's.
- **zen-browser-blood:** Zen 1.27b, Apple M2 with 8 GB, five public web pages, no window, all processes counted. Zen has
  many more features, and zen-browser-blood uses the Mac's WebKit instead of Zen's Firefox engine, which explains part of
  the gap.

## Being built

These are not published and have no confirmed results yet. An app moves up when it passes its tests and a second check.

**Developer tools**

- [yamllint](https://github.com/adrienverge/yamllint): checks YAML files
- [pre-commit](https://github.com/pre-commit/pre-commit): runs git hooks
- [commitlint](https://github.com/conventional-changelog/commitlint): checks commit messages
- [git-filter-repo](https://github.com/newren/git-filter-repo): rewrites git history
- [nodemon](https://github.com/remy/nodemon): restarts a command when files change
- [Cookiecutter](https://github.com/cookiecutter/cookiecutter): creates projects from templates
- [codespell](https://github.com/codespell-project/codespell): finds common spelling mistakes
- [markdownlint](https://github.com/DavidAnson/markdownlint): checks Markdown files
- [SVGO](https://github.com/svg/svgo): makes SVG files smaller
- vscode-blood: a code editor based on [Code - OSS](https://github.com/microsoft/vscode), just started

**Terminal tools**

- [tldr](https://github.com/tldr-pages/tldr-python-client): shows short help pages for commands
- [trash-cli](https://github.com/andreafrancia/trash-cli): moves files to a trash folder
- [jc](https://github.com/kellyjonbrazil/jc): turns the output of commands into JSON

**AI tools**

- [OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve): improves code step by step with a language model
- autoharness: learns skills for coding agents
- the local part of [EverOS](https://github.com/EverMind-AI/EverOS): keeps memories for AI agents as Markdown files

**Mac utilities**

- [MiddleClick](https://github.com/artginzburg/MiddleClick): middle click with a three-finger tap
- [FanBar](https://github.com/helson-lin/FanBar): temperatures and fan speed in the menu bar
- dockflow-blood: saves and switches Dock layouts, an original program inspired by the idea of DockFlow

Mac on Blood is not affiliated with any of the original projects.
