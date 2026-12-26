# qrcode in Blood

QR codes. A port of the Python library [qrcode](https://github.com/lincolnloop/python-qrcode) 8.3.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`QRCode` with `add_data`, `make`, `best_fit`, `get_matrix` and the options for version, error correction, mask and border

**Limits:** Gives the matrix only: no images and no text output. `add_data` takes text and bytes, but no `QRData`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build qrcode
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("qrcode")
```

## Tests

4 tests in Blood, and 217 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| A link of 50 characters | 4.23 | 0.177 | 24 times faster |
| A text of 900 characters | 73.5 | 3.15 | 23 times faster |
| One letter, with a given mask | 0.236 | 0.0244 | 9.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
