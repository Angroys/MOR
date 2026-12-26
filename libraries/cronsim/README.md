# cronsim in Blood

Times of a cron expression, the way Debian's cron finds them. A port of the Python library [cronsim](https://github.com/cuu508/cronsim) 2.9 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`CronSim` in both directions, for 5 and 6 fields with names, lists, ranges, steps, `L`, `LW` and `#`, and `CronSimError`

**Limits:** No time zones with daylight saving time, only naive times and fixed offsets. No `explain`, and the parsed sets of values are not attributes. The error text does not name the bad field.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build cronsim
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("cronsim")
```

## Tests

3 tests in Blood, and 2706 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 times of a weekday schedule | 3.92 | 0.669 | 5.9 times faster |
| Next time of 70 expressions | 2.44 | 0.575 | 4.2 times faster |
| Last 50 month ends | 2.95 | 0.165 | 18 times faster |
| Next five leap days | 0.8 | 0.0225 | 36 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
