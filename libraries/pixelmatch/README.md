# pixelmatch in Blood

Compare two screenshots and mark the differences. A port of the Python library [pixelmatch](https://github.com/whtsky/pixelmatch-py) 0.4.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`pixelmatch` with all its options, on raw RGBA data

**Limits:** The PIL helper in `pixelmatch.contrib` is not included. Image values and colours must be whole numbers from 0 to 255, and `alpha` must be from 0 to 1.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pixelmatch
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pixelmatch")
```

## Tests

3 tests in Blood, and 285 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Compare 100 x 80 pixels, 5% changed, and draw the result | 16.6 | 0.742 | 22 times faster |
| The same as bytes, without drawing | 11.5 | 0.0465 | 247 times faster |
| Two equal images of 4 x 4 pixels | 0.000295 | 0.000301 | about the same |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under ISC, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
