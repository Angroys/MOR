# ahrs in Blood

Orientation from motion sensors. A port of the Python library [ahrs](https://github.com/Mayitzin/ahrs) 0.4.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The Madgwick filter, with and without a magnetometer, for whole recordings and step by step

**Limits:** Only this one of the library's filters. Recordings must be float arrays with three columns. Results may differ in the last digits (1e-10).

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build ahrs
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("ahrs")
```

## Tests

4 tests in Blood, and 286 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 10 seconds with three sensors, 1,000 samples | 134 | 0.26 | 514 times faster |
| 10 seconds with two sensors | 75.4 | 0.227 | 332 times faster |
| One single step | 0.0777 | 0.0191 | 4.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
