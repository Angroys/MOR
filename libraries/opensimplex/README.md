# opensimplex in Blood

Smooth noise for terrain and textures. A port of the Python library [opensimplex](https://github.com/lmas/opensimplex) 0.4.5.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

All functions and the class `OpenSimplex`, in 2, 3 and 4 dimensions

**Limits:** Coordinates must be below 1e15, and arrays must have one dimension and 64-bit floats. **The original was timed without Numba.** With the optional Numba package it compiles the same functions and is much faster than shown here.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build opensimplex
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("opensimplex")
```

## Tests

3 tests in Blood, and 555 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 500 points in 2D, one call each | 10.9 | 0.572 | 19 times faster |
| A 64 x 64 texture with noise2array | 53 | 0.166 | 319 times faster |
| 300 points in 4D, one call each | 27.8 | 0.492 | 56 times faster |
| Prepare a seed | 0.809 | 0.00251 | 322 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
