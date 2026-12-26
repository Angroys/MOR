# vincenty in Blood

Exact distance between two places on the ellipsoid. A port of the Python library [vincenty](https://github.com/maurycyp/vincenty) 0.1.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`vincenty` in kilometers and miles, and a new `vincenty_many` for lists

**Limits:** The result is rounded to the millimeter as in the original. It may differ in the last digit, by a relative difference of up to 2e-12.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build vincenty
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("vincenty")
```

## Tests

3 tests in Blood, and 819 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 300 distances, one call each | 2.59 | 0.639 | 4.1 times faster |
| 300 distances in one call (new function) | 2.6 | 0.342 | 7.6 times faster |
| The same point | 0.000156 | 0.0017 | 11 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Unlicense, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
