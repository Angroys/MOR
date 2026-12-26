# pypng in Blood

Read PNG files without Pillow. A port of the Python library [pypng](https://gitlab.com/drj11/pypng) 0.20220715.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Reader` with `read`, `read_flat`, `preamble`, `chunk`, `chunks` and `palette`, for all colour types, depths and interlaced images

**Limits:** Reading only: no `Writer`, `from_array` or conversions such as `asRGBA8`. Python's own zlib unpacks the data in both versions. `read` decodes the whole image at once, so an error shows up there and not while you walk through the rows. An interlaced file that is cut off in its last pass is refused.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pypng
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pypng")
```

## Tests

3 tests in Blood, and 560 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 128 x 96 pixels with alpha | 8.29 | 0.213 | 39 times faster |
| Read 96 x 96 pixels, interlaced | 5.63 | 0.219 | 26 times faster |
| Read 1 pixel | 0.032 | 0.0178 | 1.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
