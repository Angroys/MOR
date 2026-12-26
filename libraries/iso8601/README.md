# iso8601 in Blood

Read ISO 8601 dates and times. A port of the Python library [iso8601](https://github.com/micktwomey/pyiso8601) 2.1.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The whole library: `parse_date` with `default_timezone`, `is_iso8601`, `FixedOffset`, `UTC` and `ParseError`

**Limits:** Python's own `datetime` checks the ranges of the values and builds the result, as in the original.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build iso8601
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("iso8601")
```

## Tests

4 tests in Blood, and 2610 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 500 times in UTC | 3.18 | 1.51 | 2.1 times faster |
| Read 500 times with a fraction and an offset | 4.96 | 2.61 | 1.9 times faster |
| Read 500 dates | 2.43 | 1.36 | 1.8 times faster |
| Check 500 texts | 0.997 | 0.766 | 1.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
