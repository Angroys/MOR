# colorthief in Blood

The main colours of an image. A port of the Python library [colorthief](https://github.com/fengsp/color-thief-py) 0.2.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`ColorThief(file)` with `get_color` and `get_palette`

**Limits:** Pillow still opens the image, in both versions, and its time is included. The class `MMCQ` is not offered on its own.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build colorthief
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("colorthief")
```

## Tests

3 tests in Blood, and 331 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Palette of 10 colours, 200 x 150 pixels | 101 | 0.538 | 187 times faster |
| Main colour with default quality | 63.1 | 0.31 | 203 times faster |
| Main colour of 4 x 4 pixels | 0.447 | 0.021 | 21 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
