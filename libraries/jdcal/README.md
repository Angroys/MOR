# jdcal in Blood

Julian dates, as astronomers use them. A port of the Python library [jdcal](https://github.com/phn/jdcal) 1.4.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`gcal2jd`, `jd2gcal`, `jcal2jd`, `jd2jcal` and `is_leap`, and a new `gcal2jd_many` for lists

**Limits:** Years, months and days below a thousand million. The work per date is tiny, so a single call gains little.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jdcal
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jdcal")
```

## Tests

3 tests in Blood, and 714 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 1,000 dates to Julian dates, one call each | 1.39 | 1.43 | about the same |
| 1,000 Julian dates to dates, one call each | 2.87 | 2.1 | 1.4 times faster |
| 1,000 dates in one call (new function) | 1.31 | 0.274 | 4.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-2-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
