# polyline in Blood

Google's compact text for a route. A port of the Python library [polyline](https://github.com/frederickjansen/polyline) 2.0.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode` and `decode`, with `precision` and `geojson`

**Limits:** Precision from 0 to 15, ASCII text, and numbers that fit in 64 bits. Very large whole numbers are rounded to a float first.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build polyline
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("polyline")
```

## Tests

3 tests in Blood, and 948 cases with the same result as the original. The port refused 18 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode a route of 1,000 points | 1.73 | 0.167 | 10 times faster |
| Decode a route of 1,000 points | 1.1 | 0.0669 | 16 times faster |
| Encode 2 points | 0.00502 | 0.00416 | 1.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
