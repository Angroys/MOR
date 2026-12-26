# pathfinding in Blood

Shortest paths on a grid, for example in games. A port of the Python library [pathfinding](https://github.com/brean/python-pathfinding) 1.0.23 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Grid`, `AStarFinder` and `DijkstraFinder`, with weights, all kinds of diagonal steps, the built-in heuristics and borders that can be crossed

**Limits:** No other finders, graphs, worlds, connected nodes, `grid_str`, `time_limit` or own heuristics. The nodes do not show the costs of the last search.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pathfinding
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pathfinding")
```

## Tests

4 tests in Blood, and 322 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| A* across a grid of 100 x 100, diagonal | 16.9 | 0.476 | 35 times faster |
| Dijkstra across a grid of 100 x 100 | 35 | 0.889 | 39 times faster |
| A* across a grid of 8 x 8 | 0.202 | 0.0123 | 16 times faster |
| Make a grid of 100 x 100 | 10.3 | 2.05 | 5.0 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
