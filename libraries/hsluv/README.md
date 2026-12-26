# hsluv in Blood

Colours with even lightness. A port of the Python library [hsluv](https://github.com/hsluv/hsluv-python) 5.0.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

Conversions between RGB, hexadecimal, LCh, HSLuv and HPLuv

**Limits:** The steps through XYZ and Luv are not offered. Results are compared with a tolerance of 1e-13. An input whose result is not a finite number is refused. `rgb_to_hsluv_many` converts a whole array in one call, which the original does not have.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hsluv
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hsluv")
```

## Tests

3 tests in Blood, and 2916 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Convert 500 colours to HSLuv, one call each | 5 | 1.29 | 3.9 times faster |
| Convert 500 HSLuv colours to hexadecimal | 7.02 | 2.44 | 2.9 times faster |
| Read 500 hexadecimal colours | 0.407 | 0.682 | 1.7 times slower |
| Convert 500 colours, in one call with Blood | 5.18 | 0.126 | 41 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
