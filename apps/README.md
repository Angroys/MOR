# Apps rebuilt in Blood

These apps are tested and added, and most are not full copies yet. Each one has its own repository with a README that covers building, use and all known
limits. They are first versions, for Macs with Apple silicon, and [Blood](https://github.com/anomalyco/blood) itself is
pre-alpha.

[Back to Mac on Blood](../README.md) · [Results](#results) · [Ask for an app](../../../issues/new/choose)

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

### [yamllint-blood](../../../../yamllint-blood)

Checks YAML files with the rules, configuration and reports of [yamllint](https://github.com/adrienverge/yamllint) 1.38.0.

- **Status:** first version, with all 23 rules.
- **Missing:** use as a Python library, and a few rare patterns and encodings.

### [markdownlint-blood](../../../../markdownlint-blood)

Checks and fixes Markdown files like [markdownlint-cli](https://github.com/igorshubovych/markdownlint-cli) 0.50.1, without
Node.

- **Status:** first version, with all 53 rules. The output was the same on 566 real files with five configurations.
- **Missing:** rules and configurations written in JavaScript, and configurations from npm packages.

### [pre-commit-blood](../../../../pre-commit-blood)

Runs git hooks with the commands, configuration and output of [pre-commit](https://github.com/pre-commit/pre-commit) 4.7.0.

- **Status:** first version. Some languages, such as Go and Docker, were only tested with stand-ins.
- **Missing:** nothing known that pre-commit has, except Windows.

### [commitlint-blood](../../../../commitlint-blood)

Checks commit messages with the rules and messages of [commitlint](https://github.com/conventional-changelog/commitlint)
21.3.0.

- **Status:** partial first version.
- **Missing:** configurations and plugins written in JavaScript or TypeScript.

### [git-filter-repo-blood](../../../../git-filter-repo-blood)

Rewrites the history of a git repository and gives the same commit ids as
[git-filter-repo](https://github.com/newren/git-filter-repo).

- **Status:** partial first version. Work on a fresh clone and keep the original.
- **Missing:** Python callbacks, `--sensitive-data-removal` and some other options.

### [codespell-blood](../../../../codespell-blood)

Finds and corrects common misspellings with the dictionaries of
[codespell](https://github.com/codespell-project/codespell) 2.4.3.

- **Status:** partial first version.
- **Missing:** `--interactive`, `--regex` and three other options.

### [nodemon-blood](../../../../nodemon-blood)

Restarts a command when files change and reads the same `nodemon.json` as [nodemon](https://github.com/remy/nodemon).

- **Status:** partial first version.
- **Missing:** polling, `events`, `--dump`, `watchOptions` and use as a Node module.

### [cookiecutter-blood](../../../../cookiecutter-blood)

Creates projects from local [Cookiecutter](https://github.com/cookiecutter/cookiecutter) templates.

- **Status:** partial first version.
- **Missing:** templates from Git, URLs or zip files, replay, and parts of the template language.

### [svgo-blood](../../../../svgo-blood)

Makes SVG files smaller with the safest steps of [SVGO](https://github.com/svg/svgo).

- **Status:** partial first version. SVGO's default makes files about 5% smaller.
- **Missing:** several plugins of SVGO and configuration in JavaScript.

### [vscode-blood](../../../../vscode-blood)

A code editor for macOS that aims to become a copy of Visual Studio Code, based on
[Code - OSS](https://github.com/microsoft/vscode). It uses no Electron. It is not made or endorsed by Microsoft.

- **Status:** early. Editing, search, settings and a terminal work. It was only tested without a visible window, and never measured
  against VS Code.
- **Missing:** source control, extensions, debugging and language servers.

## Terminal tools

### [tldr-blood](../../../../tldr-blood)

Shows short help pages for commands, like the
[tldr Python client](https://github.com/tldr-pages/tldr-python-client). It uses the same cache folder.

- **Status:** first version. 8,715 pages looked the same in five modes.
- **Missing:** `TLDR_ALLOW_INSECURE`, servers without TLS 1.3 and `ftp://` sources.

### [jc-blood](../../../../jc-blood)

Turns the output of common commands into JSON with the keys and values of [jc](https://github.com/kellyjonbrazil/jc) 1.27.0.

- **Status:** partial first version.
- **Missing:** most parsers of jc, YAML output and streaming.

### [trash-cli-blood](../../../../trash-cli-blood)

Moves files to a trash folder instead of deleting them, in the format of
[trash-cli](https://github.com/andreafrancia/trash-cli).

- **Status:** partial first version. Keep backups.
- **Missing:** `trash-rm`, trash folders on other volumes and several options.

## AI tools

### [openevolve-blood](../../../../openevolve-blood)

Improves code step by step with a language model: the command of
[OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve) 0.4.1.

- **Status:** first version, tested with stand-ins for the model services, not with real ones.
- **Missing:** the Python library, coevolution and the web pages.

### [autoharness-blood](../../../../autoharness-blood)

A Claude Code plugin that keeps a library of skills, like
[autoharness](https://github.com/tigerless-labs/autoharness) 0.6.0.

- **Status:** first version. 211 random sessions gave the same files, output and exit codes. Not tested in a real `claude`
  session.

### [everos-blood](../../../../everos-blood)

Keeps memories for AI agents as Markdown files. It covers only the local part of
[EverOS](https://github.com/EverMind-AI/EverOS) that needs no model.

- **Status:** first version, not a full copy.
- **Missing:** search by meaning, user profiles, the server and everything else that needs a model.

### [evo-blood](../../../../evo-blood)

Runs automated experiments in a repository: the local engine of [evo](https://github.com/evo-hq/evo).

- **Status:** partial first version.
- **Missing:** the dashboard, agents, remote runs and several commands.

### [minbpe-blood](../../../../minbpe-blood)

Trains and uses byte-pair tokenizers for language models, with the same merges and files as
[minbpe](https://github.com/karpathy/minbpe).

- **Status:** first version. Not checked with the real GPT-4 vocabulary.
- **Missing:** use as a Python library.

### [datasketch-blood](../../../../datasketch-blood)

Finds near-duplicates and estimates set similarity and distinct counts, with the methods of the Python library
[datasketch](https://github.com/ekzhu/datasketch).

- **Status:** first version. It is a command line tool, while the original is a library.
- **Missing:** storage in Redis, Cassandra and MongoDB, and GPU mode.

### [sacrebleu-blood](../../../../sacrebleu-blood)

Scores machine translations with BLEU, chrF and TER, like [sacreBLEU](https://github.com/mjpost/sacrebleu) 2.6.0.

- **Status:** first version.
- **Missing:** the MeCab and SentencePiece tokenizers, East Asian encodings and the Python API.

## Devices

### [usbfluxd-blood](../../../../usbfluxd-blood)

Shares iOS devices that are connected to other computers through one local socket, like
[usbfluxd](https://github.com/corellium/usbfluxd).

- **Status:** first version, tested with mock devices only.
- **Not tested:** a real iPhone or iPad, the system's own socket, running as root, IPv6 and long-term use.
- **Take care:** the protocol has no encryption or authentication. Use it only on networks you trust.

## Mac utilities

### [fanbar-blood](../../../../fanbar-blood)

Temperatures and fan speed in the menu bar: the core of [FanBar](https://github.com/helson-lin/FanBar).

- **Status:** partial first version. Fan control was only tested with a simulator, never on real fans.
- **Missing:** fan control from the menu, custom presets, charts, alerts and the settings window.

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
| yamllint-blood | 246 files | 0.84 to 0.93 s, 25 MB | 0.01 s, 3 MB |
| markdownlint-blood | 566 files | 5.3 s, 313 MB | 0.28 s, 16 MB |
| tldr-blood | Show a page | 0.14 s, 30 MB | 0.01 s, 2.5 MB |
| openevolve-blood | 200 iterations | 1.4 s, 172 MB | 0.50 s, 95 MB |
| autoharness-blood | One hook call | 0.10 s, 27 MB | 0.03 s, 4 MB |
| everos-blood | List 5,000 memories | 0.46 s, 49 MB | under 0.01 s, 3 MB |
| minbpe-blood | Train 512 tokens on 0.2 MB | 14.9 s, 39 MB | 0.01 s, 5 MB |
| datasketch-blood | Near-duplicates in 20,000 lines | 18 s, 176 MB | 0.4 s, 15 MB |
| sacrebleu-blood | BLEU for 3,000 lines | 0.82 s, 74 MB | 0.02 s, 5 MB |
| pre-commit-blood | `run -a`, 1,000 files | 1.01 s, 43 MB | 0.17 s, 8 MB |
| commitlint-blood | One message | 0.33 s, 76 MB | under 0.01 s, 3 MB |
| git-filter-repo-blood | Keep one folder, 8,000 commits | 1.42 s, 46 MB | 0.95 s, 7 MB |
| codespell-blood | Folder of 25 MB | 1.20 s, 35 MB | 0.09 s, 4 MB |
| nodemon-blood | Idle memory | 55 MB | 6 MB |
| cookiecutter-blood | Small template | 0.31 s, 48 MB | under 0.01 s, 3 MB |
| svgo-blood | 443 files, same steps | 1.19 s, 360 MB | 0.16 s, 55 MB |
| jc-blood | `ls -l`, 12,000 files | 0.11 s, 41 MB | 0.01 s, 6 MB |
| trash-cli-blood | Put 2,000 files | 4.2 s, 25 to 27 MB | 2.6 s, 2 to 3 MB |
| evo-blood | `status`, 500 experiments | 0.13 s, 44 MB | under 0.01 s, 5 MB |
| fanbar-blood | Memory after a minute | 12.7 MB | 10.9 MB |
| zen-browser-blood | Memory with the same five web pages | 1,354 to 1,390 MB | 393 MB |

- **httpie-blood, git-crypt-blood, usbfluxd-blood:** Apple M4. The transfer speed of usbfluxd-blood is about the same as
  the original's.
- **The other tools:** an Apple silicon Mac that was busy with other work, so the times are approximate. Each README has more
  rows. For everos-blood only parts of EverOS were measured, without its server.
- **zen-browser-blood:** Zen 1.27b, Apple M2 with 8 GB, five public web pages, no window, all processes counted. Zen has
  many more features, and zen-browser-blood uses the Mac's WebKit instead of Zen's Firefox engine, which explains part of
  the gap.

Mac on Blood is not affiliated with any of the original projects.
