# tdigest in Blood

Percentiles of a stream of numbers from a small summary. A port of the Python library [tdigest](https://github.com/CamDavidsonPilon/tdigest) 0.5.2.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`TDigest` with `update`, `batch_update`, `compress`, `percentile`, `cdf`, `trimmed_mean`, `+` and the conversions from and to dictionaries. The same seed of `random` gives the same digest

**Limits:** Values must be finite `int` or `float` and weights must not be negative. The tree of centroids, `digest.C`, is not available. A `K` divided by `delta` that is too small for the digest to shrink is refused after 200 tries within each other. The original ends in a `RecursionError` there.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build tdigest
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("tdigest")
```

## Tests

5 tests in Blood, and 261 cases with the same result as the original. The port refused 7 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Digest of 5,000 numbers at once | 115 | 6.25 | 18 times faster |
| 1,000 numbers one at a time | 17.5 | 4.44 | 3.9 times faster |
| 101 percentiles | 31 | 0.55 | 56 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
