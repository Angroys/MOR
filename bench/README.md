# Benchmarks

`daemons.py` runs programs side by side and reports memory and CPU, including the CPU of helper
processes they start. `lang/` holds the same small kernels in Rust and Blood.

Measured on an Apple M4 with 16 GB, macOS 27.2, Rust 1.100.1, Blood 0.0.23 and Node from Homebrew.
Other work was running on the machine, so treat small differences as noise.

## Agent World watcher

Two rounds of 27 seconds, all three at once, posting to a local mock server.

| Version | Memory footprint | CPU per second | Binary |
|---|---|---|---|
| Node | 39 to 40 MB | 49 ms | needs Node |
| Rust | 2.0 to 2.3 MB | 1.3 ms | 3.6 MB |
| Blood | 1.9 to 2.1 MB | 1.1 to 1.3 ms | 1.7 MB |

Most of the gain comes from no longer starting `ps` and `lsof`, not from the language alone.

## Language kernels

Best of seven runs, in milliseconds. All checksums matched.

| Kernel | Blood | Rust | Notes |
|---|---|---|---|
| Hash map, 1M inserts and lookups | 24.4 | 47.9 | Rust's default hash resists hostile keys, Blood's doesn't |
| Count 1M words | 26.3 | 76.4 | Same hash difference |
| Fibonacci 38 | 73.0 | 80.8 | 88.2 with Rust overflow checks on, which Blood always has |
| Matrix multiply, 400 x 400 | 8.8 | 8.3 | |
| Sort 2M integers | 227.8 | 35.1 | Known Blood issue: `sort` skips its fast integer path |

```sh
bench/daemons.py 27 2 rust='path/to/mor-watcher' blood='path/to/mor-watcher-blood'
```
