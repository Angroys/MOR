# croniter in Blood

The next and previous times of a cron expression. A port of the Python library [croniter](https://github.com/pallets-eco/croniter) 8.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`croniter` with all its iteration methods, `is_valid`, `match`, `match_range` and `croniter_range`, for 5, 6 and 7 fields with names, ranges, steps, `L`, `W`, `#` and aliases

**Limits:** No time zones with daylight saving time, only naive times and fixed offsets. No hashed or random fields, no `strict` and no `expand_from_start_time`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build croniter
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("croniter")
```

## Tests

3 tests in Blood, and 6307 cases with the same result as the original. The port refused 6 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 times of a weekday schedule | 4.46 | 0.782 | 5.7 times faster |
| Next time of 70 expressions | 5.17 | 0.624 | 8.3 times faster |
| Next five leap days | 0.323 | 0.0288 | 11 times faster |
| Check 70 expressions | 2.58 | 0.145 | 18 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
