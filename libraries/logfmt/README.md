# logfmt in Blood

Log lines of key=value pairs, read and written. A port of the Python library [logfmt](https://github.com/jkakar/logfmt-python) 0.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse` and `format`, with the original's treatment of quotes, flags without a value and broken lines

**Limits:** `parse` reads a stream in blocks of 512 lines, so it does not suit following a log that is still being written. Lines must be text, not bytes. Numbers other than small integers and floats, and objects, are turned into text by Python. There is no `LogfmtFormatter`, which fails in the original too. The original collects each word in a tuple that it copies for every character, and part of the gain comes from not doing that.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build logfmt
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("logfmt")
```

## Tests

3 tests in Blood, and 643 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Parse 1,000 request log lines | 35.8 | 1.6 | 22 times faster |
| Format 1,000 records | 4.51 | 0.78 | 5.8 times faster |
| Parse one line | 0.0351 | 0.00463 | 7.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
