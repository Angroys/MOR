# base91 in Blood

Binary data as text with 91 characters, shorter than Base64. A port of the Python library [base91](https://github.com/aberaud/base91-python) 1.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode` and `decode`, which skips characters outside the alphabet

**Limits:** `encode` takes bytes or bytearray, and `decode` takes text.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build base91
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("base91")
```

## Tests

3 tests in Blood, and 447 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 10 KB | 3.42 | 0.0366 | 94 times faster |
| Decode 10 KB | 3.14 | 0.0355 | 88 times faster |
| Encode 300 keys of 32 bytes | 2.94 | 0.547 | 5.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
