# jdatetime in Blood

Jalali (Persian) calendar dates. A port of the Python library [jdatetime](https://github.com/slashmili/python-jalali) 6.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The `date` class: conversion to and from Gregorian dates, day numbers, weeks, comparing, adding days and `strftime`

**Limits:** No `datetime` class, no `strptime` and no Persian month and day names.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jdatetime
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jdatetime")
```

## Tests

3 tests in Blood, and 2478 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 500 dates from Gregorian | 3.02 | 1.34 | 2.3 times faster |
| 500 dates to Gregorian | 1.06 | 0.933 | 1.1 times faster |
| Write 500 dates as text | 3.73 | 1.3 | 2.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under PSF-2.0, with the conversion under LGPL-2.1-or-later, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
