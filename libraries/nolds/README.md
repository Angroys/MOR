# nolds in Blood

Entropy, fractal dimension and memory of time series. A port of the Python library [nolds](https://github.com/CSchoel/nolds) 0.6.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`sampen`, `corr_dim`, `hurst_rs` and `dfa`

**Limits:** Lines are only fitted with `fit='poly'`, so the default `fit='RANSAC'` is refused. No `lyap_r`, `lyap_e` or `mfhurst_b`, no NaN or infinity, and only straight trends in `dfa`. Results may differ in the last digits (1e-8). `corr_dim` counts all radii in one pass and `sampen` stops early at the first value that is too far away, which explains part of the gain.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build nolds
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("nolds")
```

## Tests

4 tests in Blood, and 362 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Sample entropy of 1,000 values | 77.3 | 1.42 | 54 times faster |
| Correlation dimension of 400 values | 12 | 0.803 | 15 times faster |
| Fluctuation analysis of 1,000 values | 168 | 0.154 | 1,092 times faster |
| Sample entropy of 20 values | 0.442 | 0.00986 | 45 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
