# hashids in Blood

Short text for database numbers, such as in links. A port of the Python library [hashids](https://hashids.org/python/) 1.3.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The `Hashids` class: `encode`, `decode`, `encode_hex` and `decode_hex`

**Limits:** ASCII alphabets and numbers below 2**64 only: `decode` refuses text that stands for a larger number. The old names `encrypt` and `decrypt` are missing.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hashids
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hashids")
```

## Tests

3 tests in Blood, and 658 cases with the same result as the original. The port refused 15 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 numbers | 9.26 | 1.99 | 4.6 times faster |
| Decode 500 texts | 14.4 | 2.11 | 6.8 times faster |
| Encode ten numbers in one text | 0.0786 | 0.00497 | 16 times faster |
| Make a Hashids object | 0.0299 | 0.00449 | 6.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
