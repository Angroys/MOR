# python-barcode in Blood

EAN, Code 39 and Code 128 barcodes. A port of the Python library [python-barcode](https://github.com/WhyNotHugo/python-barcode) 0.16.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`EAN8`, `EAN13`, `EAN14`, `JAN`, `Code39`, `Code128` and `Gs1_128` with `build` and `to_ascii`

**Limits:** Gives the bars only: no SVG or image files, and no writers. The original prepares a writer for every code, and the port does not, which is part of the gain. PZN, ISBN, ITF, UPC and Codabar are not included. Only the digits 0 to 9, and not those of other scripts.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build python-barcode
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("python-barcode")
```

## Tests

4 tests in Blood, and 3912 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 EAN-13 codes | 1.7 | 0.854 | 2.0 times faster |
| 100 Code 128 codes of 20 characters | 2.38 | 0.391 | 6.1 times faster |
| 100 Code 39 codes of 20 characters | 0.993 | 0.354 | 2.8 times faster |
| Bars of one letter in Code 128 | 0.00193 | 0.00232 | 1.2 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
