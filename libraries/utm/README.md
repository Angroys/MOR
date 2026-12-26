# utm in Blood

UTM map coordinates from latitude and longitude, and back. A port of the Python library [utm](https://github.com/Turbo87/utm) 0.9.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`from_latlon` and `to_latlon` for numbers and NumPy arrays, with all options

**Limits:** Zone numbers must be `int`. `to_latlon` refuses places within about one degree of a pole, where UTM is not defined and the original gives meaningless numbers. Equal to the original within a relative difference of 1e-11. The original uses NumPy even for one number, which explains much of the gain in single calls.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build utm
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("utm")
```

## Tests

4 tests in Blood, and 731 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 500 places to UTM, one call each | 22.8 | 1.3 | 18 times faster |
| 500 places from UTM, one call each | 19.9 | 1.48 | 13 times faster |
| 100,000 places in one NumPy array | 28.4 | 8.87 | 3.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
