# toml in Blood

Reading TOML files. A port of the Python library [toml](https://github.com/uiri/toml) 0.10.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`loads` and `load`, with dates, inline tables and arrays of tables

**Limits:** No `dumps`, no other decoders. It follows the original where that differs from the TOML standard, such as refusing arrays with mixed types. Keys without quotes that have letters outside ASCII, special Unicode spaces, surrogates, and hexadecimal numbers over 64 bits are refused. Error messages have no position.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build toml
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("toml")
```

## Tests

4 tests in Blood, and 12878 cases with the same result as the original. The port refused 441 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read a project file of 39 lines | 0.521 | 0.0873 | 6.0 times faster |
| Read a lock file of 1,800 lines | 18.1 | 1.4 | 13 times faster |
| Read `a = 1` | 0.00839 | 0.00507 | 1.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
