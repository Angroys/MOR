# Mac on Blood: open source tools and Python libraries rebuilt in Blood

Popular open source command line tools, Mac apps and Python libraries, rebuilt in Blood. [Website with the full list](https://angroys.github.io/mac-on-blood/).

Many tools we use every day are small programs with a big engine behind them. Sending one web request with HTTPie starts
Python and takes about 50 MB of memory, although the work itself needs very little. Mac on Blood takes tools like that
and rebuilds them in the [Blood programming language](https://github.com/anomalyco/blood), so that they do the same job
with less memory and less processor time.

The goal is an exact copy: the same commands, the same output, the same files. If you know the original, you should not
have to learn anything new. Every tool is measured next to its original, and an app stays only if it is lighter or faster.

> **Experimental.** Blood is pre-alpha and Mac on Blood is only days old. Keep the original apps installed, and don't
> trust Mac on Blood with real secrets or fan control yet.

| Topic | What you find there | Today |
| --- | --- | --- |
| [Apps](apps/README.md) | Command line tools and Mac apps | 25 added, most of them not full copies yet |
| [Libraries](libraries/README.md) | Python libraries | 11 ready to install, 129 ports to build yourself, 24 prototypes |
| [Already built in Blood](found/README.md) | Tools by other people, not tested by us | 77 found |

[Why](#why-mac-on-blood-exists) · [How it works](#how-a-tool-gets-rebuilt) · [Quick start](#quick-start) · [Contribute](#contribute) · [Questions](#questions) · [Results](#results)

## Why Mac on Blood exists

Python and Node make it quick to write a useful tool. The cost comes later, each time the tool runs: the whole language
has to start first. You notice it in a git hook that runs on every commit, in a script that calls a tool hundreds of
times, or on a Mac with 8 GB of memory.

Blood compiles to small native programs without a garbage collector. It is also very young, and nobody knows yet how
well it works for everyday software. Mac on Blood tries to find out with real tools and real measurements, and it
publishes the cases where Blood does not win too.

## How a tool gets rebuilt

1. **Choose.** The original is open source, its license allows a port, and people use it.
2. **Study.** One version of the original is the reference. Its behavior decides what is right.
3. **Rebuild.** The port is written in Blood only, with the original's license and credits.
4. **Compare.** Both programs get the same input, and their output, messages and exit codes are compared. The cases that
   can be automated become tests.
5. **Measure.** Both run on the same Mac with the same work. Time and memory are written down, good or bad.
6. **Check again.** The results are repeated in a second, separate check before the tool joins the list.

**When is a tool added?** When its tests pass, it was compared with the original, its results held up in the second check,
and its README says what is missing. It must be lighter or faster than the original. "Added" does not mean complete: every
tool here is still a first version.

One app did not make it. FullscreenKeeper was dropped, because the
[original](https://github.com/fratayaydn/fullscreenkeeper) uses less memory.

## What works so far

- **[httpie-blood](../../../httpie-blood)** sends a small request in under 0.01 s with 3 MB of memory. HTTPie took 0.15 s
  and 50 MB. On 154 test command lines, 146 gave the same output, messages and exit code.
- **[git-crypt-blood](../../../git-crypt-blood)** encrypts a 100 MB file in 0.18 s, where git-crypt took 2.43 s. A
  repository made with either tool opens with the other.
- **[usbfluxd-blood](../../../usbfluxd-blood)** waits in the background with 2.2 MB of memory instead of 6.0 MB.
- **[zen-browser-blood](../../../zen-browser-blood)** is a small browser inspired by Zen, on the Mac's own WebKit. It is
  not a copy of Zen and does much less.
- **[yamllint-blood](../../../yamllint-blood)** and **[markdownlint-blood](../../../markdownlint-blood)** check hundreds of files
  in a fraction of a second, with the messages of the originals.
- **[pre-commit-blood](../../../pre-commit-blood)** runs three hooks on 1,000 files in 0.17 s instead of 1.01 s.
- **[tldr-blood](../../../tldr-blood)** shows a help page in 0.01 s instead of 0.14 s.
- **Six AI tools**, from tokenizers to translation scores, are on the [apps page](apps/README.md#ai-tools).
- **[11 Python libraries](libraries/README.md#ready-to-install)** can be installed with pip and used without changing your
  code. In one test task each, they were 1.7 to 74 times faster than the originals.
- **[129 smaller library ports](libraries/README.md#ports-with-code)** cover part of their originals and can be built and called
  from Python. In their main task, 111 were faster than the original and 18 were the same or slower.
- **24 more libraries** are prototypes. In a first test of one task each, 23 were faster than the original and 1 was slower.

## How the repositories fit together

Each app and each library port is in its own repository, so you can take one without the rest. This repository connects them:

- one folder per topic, with a README that lists everything in it: [`apps/`](apps/README.md) and
  [`libraries/`](libraries/README.md)
- links to the other repositories, as git submodules in `apps/` and `libraries/`
- the shared [contributing guide](CONTRIBUTING.md), [security policy](SECURITY.md) and
  [code of conduct](CODE_OF_CONDUCT.md)

## Where it is going

- Turn the partial apps into full copies.
- Close the gaps of the library ports, and make them installable with pip.
- Turn the other library prototypes into exact copies that can be installed.
- Offer ready-made downloads, so that you don't need to install Blood first.
- Add more command line tools, machine learning tools and libraries. [Tell us which](../../issues/new/choose).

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

The build steps differ a little per tool. Each README covers building, use and known limits. To get the apps that are
linked in `apps/` at once:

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
Yes, [httpie-blood](../../../httpie-blood). It uses the same request syntax and needs no Python. A small request used 3 MB
of memory, where HTTPie used 50 MB. Blood's TLS has not been audited, so use HTTPie or curl for passwords and tokens.

**Are these drop-in replacements?**
Not yet. The goal is an exact copy, and a difference from the original counts as a bug unless the README explains it.
Each README lists what is missing. Many are partial today, and [the apps page](apps/README.md) says which.

**Can I use the Python libraries?**
Yes, [11 of them](libraries/README.md#ready-to-install). After one `pip install`, your imports use the Blood version. Another
[129 ports](libraries/README.md#ports-with-code) cover part of their originals, and you build them yourself. 24 more are
prototypes and can't be installed.

**Do the tools run on Linux or Windows?**
The apps are only tested on Macs with Apple silicon, and several use macOS features. The Python libraries are
tested on Linux x86-64 and on Macs with Apple silicon.

**Are the original projects involved?**
No. Mac on Blood is independent, and the original projects do not make or endorse it.
Each README credits the original authors.

## Results

One key result per tested app. Lower is better.

| App | Measured | Original | Blood |
| --- | --- | --- | --- |
| httpie-blood | Small request | 0.15 s, 50 MB | under 0.01 s, 3 MB |
| git-crypt-blood | Encrypt a 100 MB file | 2.43 s, 19.5 MB | 0.18 s, 12.7 MB |
| usbfluxd-blood | Idle memory | 6.0 MB | 2.2 MB |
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

Zen has many more features, and zen-browser-blood uses the Mac's WebKit instead of Zen's Firefox engine, which explains
part of the gap.

[All app results](apps/README.md#results) · [All library results](libraries/README.md#results)

## License

This repository is under [GPL-3.0](LICENSE). Each app has its own license, which follows the project it is based on.
Mac on Blood is not affiliated with any of the original projects.
