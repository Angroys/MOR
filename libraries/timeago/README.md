# timeago in Blood

Say how long ago something was, such as "3 minutes ago". A port of the Python library [timeago](https://github.com/hustcc/timeago) 1.0.16 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`format` for `timedelta`, `datetime`, `date`, timestamps and texts such as `2016-05-27 21:22:20`, in all 44 languages with their plurals

**Limits:** No times without a date, which the original takes as today. In texts, numbers must be plain digits. The error text differs.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build timeago
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("timeago")
```

## Tests

3 tests in Blood, and 2902 cases with the same result as the original. The port refused 24 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 500 times in English | 1.08 | 1.1 | about the same |
| 500 times as text | 3.02 | 1.26 | 2.4 times faster |
| 500 times in Polish | 1.39 | 1.09 | 1.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
