# toposort in Blood

Sorting items so that each comes after what it depends on. A port of the Python library [toposort](https://gitlab.com/ericvsmith/toposort) 1.10 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`toposort`, `toposort_flatten` and `CircularDependencyError`

**Limits:** With `sort=False` the order inside one level can differ, because it is the order of a Python set. Long chains gain most, and from a better method: the original rebuilds its data for every level.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build toposort
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("toposort")
```

## Tests

3 tests in Blood, and 384 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 2,000 items with 6,000 dependencies | 5.67 | 2.74 | 2.1 times faster |
| 8 items | 0.00944 | 0.0113 | 1.2 times slower |
| A chain of 1,000 items | 105 | 1.08 | 97 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
