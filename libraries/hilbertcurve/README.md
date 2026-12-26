# hilbertcurve in Blood

Positions along a Hilbert curve, in any number of dimensions. A port of the Python library [hilbertcurve](https://github.com/galtay/hilbertcurve) 2.0.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`HilbertCurve` with all four conversions between distances and points

**Limits:** Curves with p * n up to 64 bits, `n_procs=0`, and lists or tuples but no NumPy arrays. The single conversions refuse values outside the curve, where the original returns a meaningless number.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hilbertcurve
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hilbertcurve")
```

## Tests

4 tests in Blood, and 322 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Distances of 1,000 points in two dimensions | 13.1 | 0.607 | 21 times faster |
| 1,000 distances to points in three dimensions | 7.16 | 0.454 | 16 times faster |
| Distances of 1,000 points, one call each | 12.6 | 3.34 | 3.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
