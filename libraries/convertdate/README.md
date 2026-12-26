# convertdate in Blood

Dates in the Hebrew, Islamic, Julian, Indian, Coptic and other calendars. A port of the Python library [convertdate](https://github.com/fitnr/convertdate) 2.5.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`to_jd`, `from_jd`, `to_gregorian` and `from_gregorian` for `gregorian`, `julian`, `hebrew`, `islamic`, `indian_civil`, `coptic` and `iso`, and `to_jd` and `from_jd` for `ordinal`

**Limits:** No Persian, Mayan, Bahai, French, Armenian or positivist calendar, no holidays, month lists or text. Whole numbers below a million. A large part of the Hebrew gain comes from the original's deprecation warnings, which it raises inside its own loops.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build convertdate
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("convertdate")
```

## Tests

3 tests in Blood, and 5296 cases with the same result as the original. The port refused 40 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 dates to the Islamic calendar | 0.432 | 0.502 | 1.2 times slower |
| 200 dates to the Hebrew calendar | 16.8 | 0.584 | 29 times faster |
| 200 dates to the Julian calendar | 0.272 | 0.454 | 1.7 times slower |
| 200 dates to Julian days | 0.143 | 0.261 | 1.8 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
