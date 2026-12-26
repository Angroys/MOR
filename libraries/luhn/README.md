# luhn in Blood

Luhn check digits, as on bank cards. A port of the Python library [luhn](https://github.com/mmcloughlin/luhn) 0.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`checksum`, `verify`, `generate` and `append`

**Limits:** ASCII text only. The original also takes digits of other scripts and lists of digits.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build luhn
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("luhn")
```

## Tests

3 tests in Blood, and 396 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Check 500 card numbers | 1.5 | 0.413 | 3.6 times faster |
| Make 500 check digits | 1.67 | 0.419 | 4.0 times faster |
| Checksum of 10,000 digits | 1.28 | 0.0164 | 78 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
