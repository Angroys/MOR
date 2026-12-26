# pytimeparse in Blood

Seconds from text such as "1h 32m". A port of the Python library [pytimeparse](https://github.com/wroberts/pytimeparse) 1.1.10 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse` (`timeparse`) with `granularity`

**Limits:** ASCII text only, up to 12 digits before and 9 after the dot in one number.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pytimeparse
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pytimeparse")
```

## Tests

4 tests in Blood, and 1371 cases with the same result as the original. The port refused 10 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 210 durations | 1.29 | 0.391 | 3.3 times faster |
| 200 texts that are no durations | 0.422 | 0.359 | 1.2 times faster |
| One short text | 0.00406 | 0.0019 | 2.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
