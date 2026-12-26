# kdtree in Blood

Finding the nearest points in space. A port of the Python library [kdtree](https://github.com/stefankoegl/kdtree) 1.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`create`, `search_knn`, `search_nn`, `search_nn_dist`, `range_search`, `inorder` and the nodes

**Limits:** The tree is built once: no `add`, `remove` or `rebalance`. No own distance or axis functions, and searches start at the root. Distances agree to 15 digits: the original squares with `math.pow`, which rounds the last bit differently in about 1 of 1,000 cases.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build kdtree
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("kdtree")
```

## Tests

3 tests in Blood, and 536 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Nearest of 2,000 points, 100 times | 5.39 | 0.85 | 6.3 times faster |
| 10 nearest of 2,000 points, 100 times | 13.1 | 2.87 | 4.6 times faster |
| Build a tree of 2,000 points | 7.59 | 1.58 | 4.8 times faster |
| Build a tree of 5 points and search once | 0.0278 | 0.0141 | 2.0 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under ISC, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
