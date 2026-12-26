# mercantile in Blood

Web map tiles, their bounds and quadkeys. A port of the Python library [mercantile](https://github.com/mapbox/mercantile) 1.2.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`tile`, `tiles`, `bounds`, `ul`, `xy`, `xy_bounds`, `lnglat`, `quadkey`, `quadkey_to_tile`, `parent`, `children`, `neighbors`, `bounding_tile` and `simplify`

**Limits:** No GeoJSON functions and no command line. Zoom 0 to 30 (28 for `simplify`). Tile numbers are exact, and coordinates are equal within a relative difference of 1e-12. `simplify` gains from a better method, and `parent` is plain Python.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build mercantile
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("mercantile")
```

## Tests

3 tests in Blood, and 3228 cases with the same result as the original. The port refused 55 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Tile for each of 500 places | 0.759 | 1.25 | 1.6 times slower |
| Bounds of 500 tiles | 0.935 | 1.68 | 1.8 times slower |
| All 1,190 tiles in a box | 0.545 | 0.341 | 1.6 times faster |
| Simplify 1,190 tiles | 71.9 | 0.945 | 76 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
