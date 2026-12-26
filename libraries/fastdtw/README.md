# fastdtw in Blood

Aligning two time series of different speed. A port of the Python library [fastdtw](https://github.com/slaypni/fastdtw) 0.3.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`fastdtw` and `dtw` for series of numbers or points, with any p-norm as distance

**Limits:** No distance functions written in Python. The original is its pure Python version, which pip installs when its C++ part is not built. The port keeps the search window as ranges and not as a set of cells, which explains part of the gain. Distances may differ in the last digits (1e-12).

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build fastdtw
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("fastdtw")
```

## Tests

4 tests in Blood, and 227 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Align two series of 1,000 values | 69 | 0.35 | 197 times faster |
| Exact alignment of 120 values | 33.8 | 0.101 | 335 times faster |
| Align two series of 3 values | 0.0457 | 0.0126 | 3.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
