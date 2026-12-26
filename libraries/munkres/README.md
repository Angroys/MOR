# munkres in Blood

The cheapest way to assign workers to jobs (Hungarian method). A port of the Python library [munkres](https://pypi.org/project/munkres/) 3.0.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Munkres.compute`, `pad_matrix`, `make_cost_matrix`, `DISALLOWED` and `UnsolvableMatrix`

**Limits:** Costs must be `int` or `float`. Integers near 2**53, `Decimal` and `Fraction` are refused. None of the many extra solvers of version 3. The original solves matrices with 16 or more cells in C. The port follows both of its methods, so it also picks the same one of several equally good assignments.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build munkres
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("munkres")
```

## Tests

4 tests in Blood, and 822 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 50 x 50 integers | 1.56 | 0.445 | 3.5 times faster |
| 200 x 200 floats | 33.1 | 3.19 | 10 times faster |
| 3 x 3 integers | 0.0182 | 0.0093 | 2.0 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original munkres already uses compiled code, and that is what the port was compared with.

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
