# runstats in Blood

Mean, variance, skewness and regression of a stream of numbers. A port of the Python library [runstats](https://github.com/grantjenks/python-runstats) 2.0.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Statistics` and `Regression` with all their methods

**Limits:** No `ExponentialStatistics`. Values become 64-bit floats, so a large whole number loses digits, and `minimum` returns a float. Results may differ in the last digits (1e-9). The original is its pure Python version, which is what pip installs for Python 3.11 on Linux.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build runstats
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("runstats")
```

## Tests

4 tests in Blood, and 451 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Statistics of a list of 10,000 numbers | 9.17 | 0.489 | 19 times faster |
| Regression of 10,000 pairs | 20.9 | 2.58 | 8.1 times faster |
| Add 1,000 numbers one by one | 0.862 | 0.679 | 1.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
