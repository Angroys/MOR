# pymannkendall in Blood

Testing whether a time series goes up or down. A port of the Python library [pymannkendall](https://github.com/mmhs013/pyMannKendall) 1.4.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`original_test`, `hamed_rao_modification_test` and `sens_slope`

**Limits:** The other tests for seasons, regions and several series are missing. One series at a time and no infinity. Results may differ in the last digits (1e-11). The original already uses NumPy inside its loops.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pymannkendall
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pymannkendall")
```

## Tests

4 tests in Blood, and 276 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Trend test for 365 values | 8.57 | 0.614 | 14 times faster |
| Modified test for 365 values | 9.92 | 0.709 | 14 times faster |
| Slope of 2,000 values | 40.5 | 14.1 | 2.9 times faster |
| Trend test for 8 values | 0.758 | 0.0165 | 46 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
