# mor-watcher in Blood

A trial of the [Blood](https://github.com/anomalyco/blood) language: the same program as
`apps/mor-watcher`, which reports running AI coding agents to an Agent World status bridge.
It takes the same options, environment variables and config file (`examples/config.json`).

Blood is an early pre-alpha language, so this is an experiment. Use the Rust version for real work.

## Build

Needs Blood 0.0.23 on Apple silicon and the Xcode Command Line Tools.

```sh
blood test
blood build watcher.main -o mor-watcher-blood
./mor-watcher-blood --once   # prints one snapshot and sends nothing
```

## Differences from the Node original

- It asks the kernel about processes directly instead of starting `ps` and `lsof` every 3 seconds.
- "Working" means more than 0.5% CPU since the last check. The original uses the decaying average from `ps`.
- Workspace names come from the config file.
- Failed posts don't say why beyond the HTTP status.

HTTPS uses Blood's own TLS, which its authors say is unaudited. Don't send a real token over it.
