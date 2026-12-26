# packaging in Blood

Python package versions and names. A port of the Python library [packaging](https://github.com/pypa/packaging) 26.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Version`, `parse`, `canonicalize_version` and `canonicalize_name`

**Limits:** No specifiers such as `>=1.0`, no requirements, markers or tags. Versions over 4,000 characters are refused. Sorting compares a prepared key, as the original does. Plain versions and names are slower than in the original, because the call from Python costs more than the work.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build packaging
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("packaging")
```

## Tests

4 tests in Blood, and 5415 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Parse and sort 1,000 mixed versions | 7.27 | 4.55 | 1.6 times faster |
| Parse and sort 1,000 plain versions such as 1.2.3 | 3.07 | 4.23 | 1.4 times slower |
| Normalize 1,000 names | 0.288 | 1.79 | 6.2 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0 OR BSD-2-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
