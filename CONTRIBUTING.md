# Contributing to Mac on Blood

Thank you for helping. Small changes are welcome, and so are test reports without any code.

## Pick something

- **Try a tool.** Run it next to the original and report what differs.
- **Fix something small.** Look for the "good first issue" label in the tool's repository or
  [in this one](../../labels/good%20first%20issue), or take one item from the "Missing" list in a tool's README. Say in an
  issue that you are working on it.
- **Port a new tool.** Open a [port request](../../issues/new/choose) first, so two people don't
  do the same work.

A good tool to port:

- is open source, with a license that allows a port
- is used by many people
- is small enough to finish, and its output can be compared by a script
- starts slowly or uses much memory today, often because it needs Python or Node
- has no good Blood version yet; check [the ones we found](found/README.md) first

## Where changes go

Each app and library has its own repository, linked in [`apps/`](apps/README.md) and [`libraries/`](libraries/README.md). Open pull requests for a tool there. This repository holds
the overview, the shared documents and the links.

Fork and clone the tool's repository, not Mac on Blood. The links in both folders are relative, so `--recurse-submodules`
fails in a fork of Mac on Blood unless you forked every tool too.

## Folders and lists

This repository has one folder per topic, and each folder has a README that lists everything in it:

- [`apps/`](apps/README.md): apps, with links to their repositories
- [`libraries/`](libraries/README.md): Python libraries
- [`found/`](found/README.md): tools other people have already built in Blood

**Every ported library must have its own public repository**, `<name>-blood`, and be linked here as a git submodule in
`libraries/`. Port code never goes into this repository. The repository has the Blood code, a small Python side and a `suite.py`
that compares it with the original and times both. [base58-blood](../../../base58-blood) is a short example to copy. Run
`python3 run.py all` before you open a pull request there. A new port also gets a row on its page in
[`libraries/topics/`](libraries/topics).

To add something else, edit the README of its topic. An app belongs in the main list only after it passed its tests and a second
check. Until then it goes under "Being built", without numbers. If the counts change, update the main README too.

A new topic gets a new folder with a README, and a row in the table at the top of the main README. Create it when there is
something to list, not before. When a topic page gets too long to read, split it by domain into one page each, and keep
the topic's README as the short index.

## Set up

You need a Mac with Apple silicon, macOS 15 or later, the Xcode Command Line Tools and **Blood 0.0.23**. Other versions
may not work.

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.23
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

New to Blood? Start with its [guide](https://github.com/anomalyco/blood/tree/HEAD/docs/guide). Tools are written in Blood
only. Please don't add Rust, C or other helpers.

In your clone, turn on the checks for secrets and private data, if the repository has a `.githooks` folder:

```sh
git config core.hooksPath .githooks
```

The checks also refuse commits with a normal email address. Use the
[noreply address](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-email-preferences/setting-your-commit-email-address)
that GitHub gives you.

## Build and test

```sh
blood pkg fetch     # only if the tool uses packages
blood check
blood lint
blood test
```

The build command differs per tool, so use the one in its README. Some tools need extra steps for their tests, and the
README says so. Tests must not touch real user files, real devices or public servers.

## The exact-copy rule

A port behaves like the original: the same options, output, messages, exit codes and file formats.

- Compare with a fixed version of the original, and name that version in the README.
- Run the same commands through both programs and compare the results. Add the cases as tests where you can.
- An unsupported option must stop with a clear message. Never ignore it silently.
- List what is missing and what differs on purpose in the README. A safer behavior is a good reason to differ.
- Keep the original's license, copyright and credits. Don't use its logo, and don't suggest that its authors are involved.

## Measure fairly

- Use a release build, and compare with a named version of the original on the same Mac.
- Give both programs the same input, and check that both gave the same result.
- Run each case at least three times. Report the median time and the highest peak memory. `/usr/bin/time -l` shows both.
- Include start-up, a normal case and a large case.
- Say which Mac you used, and whether it was busy.
- Report the cases where Blood is slower or uses more memory too.

A tool that is neither lighter nor faster than its original is not kept.

## Pull request checklist

- [ ] It changes one thing, and the description says what and why.
- [ ] `blood check`, `blood lint` and `blood test` pass with Blood 0.0.23.
- [ ] The behavior was compared with the original, or the difference is explained.
- [ ] The README is up to date, including "Missing" and any measurements.
- [ ] The description says what was not tested.
- [ ] There are no secrets or personal data.

## No secrets

Never commit passwords, tokens, keys, `.env` files, email addresses, home folder paths or private network addresses. This
includes test data and logs. Use `example.org` and made-up values. If a check blocks your commit, remove the data. Don't
skip the check. If you already pushed a real secret, revoke it first, because deleting it from git is not enough.

## Problems in Blood itself

If the compiler is at fault, open a
[Blood compiler problem](../../issues/new/choose) here with a small example. You can also report
it to [Blood](https://github.com/anomalyco/blood/issues). That project welcomes issues but does not take outside pull
requests.

Everyone here follows the [code of conduct](CODE_OF_CONDUCT.md). Report security problems [privately](SECURITY.md).
