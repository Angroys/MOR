# similaritymeasures in Blood

Measuring how alike two curves are. A port of the Python library [similaritymeasures](https://github.com/cjekel/similarity_measures) 1.5.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`frechet_dist`, `dtw`, `dtw_path`, `area_between_two_curves`, `curve_length_measure` and `pcm`

**Limits:** `dtw` knows the metrics euclidean, cityblock, chebyshev and sqeuclidean. No NaN or infinity. The three curve functions need float64 arrays. Results may differ in the last digits (1e-9). The original already uses compiled NumPy and SciPy for some steps.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build similaritymeasures
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("similaritymeasures")
```

## Tests

3 tests in Blood, and 412 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Frechet distance of two curves with 200 points | 36.4 | 0.317 | 115 times faster |
| Area between curves with 200 and 100 points | 25.5 | 0.0532 | 479 times faster |
| Partial curve mapping, 200 points | 6.08 | 0.931 | 6.5 times faster |
| Frechet distance of two curves with 5 points | 0.0286 | 0.0125 | 2.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
