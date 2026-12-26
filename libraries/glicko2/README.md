# glicko2 in Blood

Glicko-2 ratings for players of a game. A port of the Python library [glicko2](https://github.com/deepy/glicko2) 2.1.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

the whole `Player` class

**Limits:** Results agree to 11 digits, because the last bits of `exp` and `log` differ. After an error the player keeps the old values, while the original may already have changed the volatility.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build glicko2
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("glicko2")
```

## Tests

3 tests in Blood, and 160 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 100 rating periods with 10 games | 3.68 | 0.74 | 5.0 times faster |
| 200 periods with one game | 1.76 | 1.08 | 1.6 times faster |
| One period with 2,000 games | 5.63 | 0.457 | 12 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
