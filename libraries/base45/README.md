# base45 in Blood

Base45 text, as in the QR codes of health certificates. A port of the Python library [base45](https://github.com/kirei/python-base45) 0.4.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`b45encode` and `b45decode`, which is the whole library

**Limits:** Input for `b45encode` must be bytes, a bytearray or a memoryview, not a list of numbers.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build base45
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("base45")
```

## Tests

3 tests in Blood, and 435 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 bytes, one QR code | 0.0887 | 0.00273 | 33 times faster |
| Decode 500 bytes | 0.0784 | 0.00228 | 34 times faster |
| Encode 11 bytes | 0.00217 | 0.00172 | 1.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-2-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
