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

### [yamllint-blood](../../../../yamllint-blood)

Checks YAML files with the rules, configuration and reports of [yamllint](https://github.com/adrienverge/yamllint) 1.38.0.

- **Status:** first version, with all 23 rules.
- **Missing:** use as a Python library, and a few rare patterns and encodings.

### [markdownlint-blood](../../../../markdownlint-blood)

Checks and fixes Markdown files like [markdownlint-cli](https://github.com/igorshubovych/markdownlint-cli) 0.50.1, without
Node.

- **Status:** first version, with all 53 rules. The output was the same on 566 real files with five configurations.
- **Missing:** rules and configurations written in JavaScript, and configurations from npm packages.

## Terminal tools

### [tldr-blood](../../../../tldr-blood)

Shows short help pages for commands, like the
[tldr Python client](https://github.com/tldr-pages/tldr-python-client). It uses the same cache folder.

- **Status:** first version. 8,715 pages looked the same in five modes.
- **Missing:** `TLDR_ALLOW_INSECURE`, servers without TLS 1.3 and `ftp://` sources.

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
| zen-browser-blood | Memory with the same five web pages | 1,354 to 1,390 MB | 393 MB |

- **httpie-blood, git-crypt-blood, usbfluxd-blood:** Apple M4. The transfer speed of usbfluxd-blood is about the same as
  the original's.
- **The other tools:** an Apple silicon Mac that was busy with other work, so the times are approximate. Each README has more
  rows. For everos-blood only parts of EverOS were measured, without its server.
- **zen-browser-blood:** Zen 1.27b, Apple M2 with 8 GB, five public web pages, no window, all processes counted. Zen has
  many more features, and zen-browser-blood uses the Mac's WebKit instead of Zen's Firefox engine, which explains part of
  the gap.

## Being built

These are not published and have no confirmed results yet. An app moves up when it passes its tests and a second check.

**Developer tools**

- [pre-commit](https://github.com/pre-commit/pre-commit): runs git hooks
- [commitlint](https://github.com/conventional-changelog/commitlint): checks commit messages
- [git-filter-repo](https://github.com/newren/git-filter-repo): rewrites git history
- [nodemon](https://github.com/remy/nodemon): restarts a command when files change
- [Cookiecutter](https://github.com/cookiecutter/cookiecutter): creates projects from templates
- [codespell](https://github.com/codespell-project/codespell): finds common spelling mistakes
- [SVGO](https://github.com/svg/svgo): makes SVG files smaller
- vscode-blood: a code editor based on [Code - OSS](https://github.com/microsoft/vscode), just started

**Terminal tools**

- [trash-cli](https://github.com/andreafrancia/trash-cli): moves files to a trash folder
- [jc](https://github.com/kellyjonbrazil/jc): turns the output of commands into JSON

Mac on Blood is not affiliated with any of the original projects.
