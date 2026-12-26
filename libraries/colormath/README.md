# colormath in Blood

How different two colours look. A port of the Python library [colormath](https://github.com/gtaylor/python-colormath) 3.0.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`delta_e_cie1976`, `delta_e_cie1994`, `delta_e_cie2000` and `delta_e_cmc` of `color_diff_matrix`

**Limits:** No conversions between colour spaces. The versions for two colour objects in `color_diff` are not offered: in the original they fail with NumPy 1.23 or later. Only 64-bit floats, and no weight of 0. Results are compared with a tolerance of 1e-12. The original already uses NumPy.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build colormath
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("colormath")
```

## Tests

3 tests in Blood, and 264 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| CIE 2000, one colour against 256 | 0.364 | 0.0697 | 5.2 times faster |
| CIE 2000, one colour against 100,000 | 67.3 | 21.6 | 3.1 times faster |
| CIE 1976, one colour against 256 | 0.035 | 0.0149 | 2.3 times faster |
| CIE 2000, two colours | 0.188 | 0.0131 | 14 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
