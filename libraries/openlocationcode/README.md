# openlocationcode in Blood

Google's plus codes for places. A port of the Python library [openlocationcode](https://github.com/google/open-location-code) 1.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

All functions: `encode`, `decode`, `isValid`, `isShort`, `isFull`, `shorten` and `recoverNearest`

**Limits:** A longitude beyond a million degrees is refused. The original loops for a very long time there.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build openlocationcode
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("openlocationcode")
```

## Tests

4 tests in Blood, and 5868 cases with the same result as the original. The port refused 6 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 places | 2.19 | 0.794 | 2.8 times faster |
| Decode 500 codes | 5.59 | 1.42 | 3.9 times faster |
| Shorten 500 codes | 7.83 | 1.33 | 5.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
