# humanfriendly in Blood

File sizes, lengths and time spans that people can read and type. A port of the Python library [humanfriendly](https://github.com/xolox/python-humanfriendly) 10.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`format_size`, `parse_size`, `format_timespan`, `parse_timespan`, `format_length`, `parse_length`, `format_number` and `round_number`

**Limits:** Nothing for terminals: no tables, spinners, prompts or colors, and no `parse_date`. Refuses text outside ASCII, numbers that are not `int` or `float`, lengths over 15 digits and time spans over 18 digits. The parsers have shorter error messages.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build humanfriendly
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("humanfriendly")
```

## Tests

3 tests in Blood, and 9885 cases with the same result as the original. The port refused 773 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Format 500 sizes | 2.51 | 1.83 | 1.4 times faster |
| Parse 500 sizes | 3.32 | 1.33 | 2.5 times faster |
| Format 500 time spans | 7.03 | 2.37 | 3.0 times faster |
| Format one number | 0.004 | 0.00236 | 1.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
