# base36 in Blood

Whole numbers as short text with the digits 0-9 and a-z. A port of the Python library [base36](https://github.com/tonyseek/python-base36) 0.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`dumps` and `loads`, with numbers of any size, signs, spaces and underscores

**Limits:** `loads` takes ASCII only, so it refuses digits from other scripts, which Python's `int` accepts. The original's `loads` is Python's built-in `int(text, 36)`, which is C.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build base36
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("base36")
```

## Tests

4 tests in Blood, and 514 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Write 500 numbers of 63 bits | 0.933 | 0.923 | about the same |
| Read 500 numbers of 63 bits | 0.0761 | 0.465 | 6.1 times slower |
| Write 500 numbers of 128 bits | 1.94 | 1.06 | 1.8 times faster |
| Write a number of 8192 bits | 1.08 | 0.0955 | 11 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
