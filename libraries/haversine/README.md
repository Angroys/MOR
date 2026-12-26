# haversine in Blood

Distance between two places on the globe. A port of the Python library [haversine](https://github.com/mapado/haversine) 2.9.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`haversine`, `haversine_vector` and `inverse_haversine`, in all units

**Limits:** `haversine_vector` has no `normalize`, and `inverse_haversine_vector` is missing. The longitude that `inverse_haversine` gives for a start at a pole is rounding noise and can differ. Otherwise equal to the original within a relative difference of 1e-12. The original was measured without the optional Numba.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build haversine
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("haversine")
```

## Tests

3 tests in Blood, and 754 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 1,000 distances, one call each | 1.13 | 1.51 | 1.3 times slower |
| 1,000 targets, one call each | 0.8 | 1.93 | 2.4 times slower |
| Matrix of 1,000 by 1,000 with NumPy | 91.6 | 100 | about the same |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
