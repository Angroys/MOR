# astral in Blood

Sunrise, sunset, twilight and the position of the sun. A port of the Python library [astral](https://github.com/sffjunkie/astral) 3.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/dates.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Observer` and, from `astral.sun`, `sun`, `dawn`, `sunrise`, `noon`, `midnight`, `sunset`, `dusk`, `daylight`, `night`, `twilight`, `golden_hour`, `blue_hour`, `time_at_elevation`, `zenith`, `azimuth` and `elevation`

**Limits:** No moon, no city list, no `LocationInfo` and no `rahukaalam`. An `Observer` cannot be changed. Times are equal within 10 microseconds and angles within a relative 1e-10.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build astral
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("astral")
```

## Tests

3 tests in Blood, and 4183 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Sun times of 60 days | 3.68 | 1.43 | 2.6 times faster |
| Elevation at 144 times | 0.87 | 0.513 | 1.7 times faster |
| One sunrise | 0.0122 | 0.00505 | 2.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
