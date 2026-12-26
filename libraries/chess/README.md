# chess in Blood

The rules of chess: legal moves, check and checkmate. A port of the Python library [chess](https://github.com/niklasf/python-chess) 2.1.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Board` from a FEN with `legal_moves`, `push`, `push_uci`, `fen`, `is_check`, `is_checkmate` and `is_stalemate`

**Limits:** No SAN, PGN, engines, opening books, Chess960 or variants, no `pop` and no draw rules. `push` accepts only legal moves, and a side may have only one king. `perft` is an extra; the original needs a loop in Python for it.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build chess
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("chess")
```

## Tests

4 tests in Blood, and 3111 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Legal moves of 120 positions | 5.87 | 2.19 | 2.7 times faster |
| Play a game of 80 moves | 1.17 | 0.305 | 3.8 times faster |
| Count the 2,039 positions after two moves | 3.03 | 0.0308 | 98 times faster |
| Read one FEN | 0.0667 | 0.00468 | 14 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under GPL-3.0-or-later, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
