# intelhex in Blood

Intel HEX files for microcontrollers. A port of the Python library [intelhex](https://github.com/python-intelhex/intelhex) 2.3.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`IntelHex`: loading HEX, binary data and dictionaries, `tobinstr`, `tobinarray`, `tobinfile`, `write_hex_file`, `todict`, `addresses`, `segments`, `minaddr` and `maxaddr`

**Limits:** No access to single bytes with `ih[address]`, no `merge`, `puts`, `gets`, `dump` or `IntelHex16bit`, and none of the command line tools. Part of the gain is a better method: the port keeps blocks of memory, and the original a dictionary with one entry per byte. Error messages are shorter.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build intelhex
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("intelhex")
```

## Tests

3 tests in Blood, and 875 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Turn a HEX file of 64 KB into bytes | 24.3 | 1.02 | 24 times faster |
| Write 64 KB as a HEX file | 25.3 | 0.228 | 111 times faster |
| Read a file with two records | 0.0211 | 0.00902 | 2.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
