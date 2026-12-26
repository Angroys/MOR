# intervaltree in Blood

Finding the intervals at a point or in a range. A port of the Python library [intervaltree](https://github.com/chaimleib/intervaltree) 3.2.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

building an `IntervalTree` and the queries `at`, `overlap`, `envelop`, `overlaps` and `tree[...]`

**Limits:** The tree is built once: no `add`, `remove`, `chop`, `split` or `merge`. Bounds must be `int` or `float`, so dates have to be turned into numbers. Uses a simpler tree than the original. An instance must not be used by two threads at once.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build intervaltree
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("intervaltree")
```

## Tests

3 tests in Blood, and 4626 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Intervals at a point, 200 times in 2,000 | 1.03 | 0.968 | about the same |
| Intervals in a range, 200 times in 2,000 | 22 | 1.88 | 12 times faster |
| Build a tree of 2,000 intervals | 15.9 | 2.47 | 6.4 times faster |
| Build a tree of 4 intervals and ask once | 0.0284 | 0.0147 | 1.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
