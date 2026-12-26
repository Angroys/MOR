# binpacking in Blood

Dividing weights over bins. A port of the Python library [binpacking](https://github.com/benmaier/binpacking) 2.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`to_constant_bin_number` and `to_constant_volume`, for lists, dictionaries and lists of tuples

**Limits:** Weights must be `int` or `float` below 2**53. No CSV functions, no command line and none of the newer NumPy functions.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build binpacking
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("binpacking")
```

## Tests

4 tests in Blood, and 508 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Divide 2,000 weights over 20 bins | 2.09 | 0.644 | 3.2 times faster |
| Pack 2,000 weights into bins of 500 | 9.45 | 0.674 | 14 times faster |
| Divide a dictionary with 2,000 weights over 20 bins | 2.76 | 0.828 | 3.3 times faster |
| Pack 6 weights | 0.012 | 0.00745 | 1.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
