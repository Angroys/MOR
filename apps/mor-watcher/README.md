# mor-watcher

Reports the AI coding agents running on a Mac (Claude, Codex, OpenCode, Gemini, Cursor, and OpenRouter through several
tools) to an Agent World status bridge every 3 seconds. Only the agent,
provider and model names, the project folder name, git branch and session title are sent. Command lines, URLs and
environment values are not, and key-like strings are cut from titles.

## Usage

```sh
cargo build --release -p mor-watcher
mor-watcher --once      # print one snapshot as JSON, send nothing
STATUS_BRIDGE_HOST=bridge.example mor-watcher
```

| Variable | Default |
| --- | --- |
| `STATUS_BRIDGE_URL` | `http://$STATUS_BRIDGE_HOST:5174` |
| `STATUS_BRIDGE_HOST` | `127.0.0.1` |
| `BRIDGE_TOKEN` | none; sent as a bearer token |
| `AGENT_SOURCE` | `mac-mini` |
| `AGENT_LOCATION` | `home` |
| `MOR_WATCHER_CONFIG` | `~/.config/mor-watcher/config.json` |

The optional config names the person, the machine and your project folders; see
[examples/config.json](examples/config.json). `folders` match whole folder names, `prefixes` match the start of a folder
name up to a word boundary, and the first match wins.

## What differs from the original

- **No child processes.** The original starts `ps` once and `lsof` once per agent on every poll. This asks the kernel
  directly through libproc and sysctl.
- **CPU use is measured differently.** `ps` reports a decaying average. This divides the CPU time used since the previous
  poll by the time that passed (since the process started, if it is new). The rule is unchanged: more than 0.5% of a core
  counts as working, for 20 seconds. Processes near that line can be judged differently, and startup takes 0.5 seconds
  longer because the first measurement needs two samples.
- **Names come from the config.** The person's name and the workspace list were written into the original. Without a
  config, the person is `Mac user` and the project is the folder name.
- **Only your own processes are seen.** `ps` runs as root and also sees agents started by other users.
- Folder names with accents or other non-ASCII characters are reported as they are, not in `lsof`'s escaped form.

As in the original, a command path is cut at its first space, so an agent installed under a path containing a space may be
missed or named after the part before the space.

## Measured

On an Apple M4 with about 540 processes and 7 agent sessions: 2.8 MB of memory and about 0.12% of one core, over one
minute. The original's Node process used 29 MB and averaged 0.21% of a core over a day, not counting the `ps` and `lsof`
processes it starts.

## Credit

A port of `watch-mac-agents.mjs` from Agent World.
