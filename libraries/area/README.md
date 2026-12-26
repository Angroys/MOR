# area in Blood

Area of a GeoJSON shape on the globe. A port of the Python library [area](https://github.com/scisco/area) 1.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`area` for `Polygon`, `MultiPolygon` and `GeometryCollection`, as a dict or as JSON text

**Limits:** Equal to the original within a relative difference of 1e-12. Reading the coordinates out of Python lists takes most of the time.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build area
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("area")
```

## Tests

3 tests in Blood, and 261 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Polygon with 5,000 points | 1.89 | 0.874 | 2.2 times faster |
| 100 polygons with 30 points | 1.12 | 0.642 | 1.7 times faster |
| One square | 0.00256 | 0.00446 | 1.7 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-2-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
