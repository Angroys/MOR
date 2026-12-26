# lttb in Blood

Thinning out time series for charts without losing the peaks. A port of the Python library [lttb](https://git.sr.ht/~javiljoen/lttb-numpy) 0.3.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`downsample` with the default checks

**Limits:** No own validators. The original already uses NumPy inside each bucket, so the gain is smaller with few, large buckets.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build lttb
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("lttb")
```

## Tests

3 tests in Blood, and 156 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Thin 100,000 points to 1,000 | 30.6 | 0.545 | 56 times faster |
| Thin 100,000 points to 10 | 3.56 | 0.427 | 8.3 times faster |
| Thin 50 points to 10 | 0.256 | 0.00653 | 39 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
