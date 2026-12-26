# tripy in Blood

Triangles for a polygon. A port of the Python library [tripy](https://github.com/linuxlewis/tripy) 1.0.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`earclip` and `calculate_total_area`

**Limits:** Same method and same order of triangles as the original, also where it gives up on a polygon that crosses itself. No NaN, infinity or whole numbers over 2^25. Compared on Python 3.11: newer versions add floats up in another way, which can change the last digit of the original.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build tripy
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("tripy")
```

## Tests

4 tests in Blood, and 324 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Polygon with 200 corners | 101 | 0.35 | 287 times faster |
| Polygon with 5 corners | 0.0256 | 0.00798 | 3.2 times faster |
| Area of 198 triangles | 0.296 | 0.218 | 1.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
