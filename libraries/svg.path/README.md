# svg.path in Blood

Reading, writing and measuring the paths of SVG images. A port of the Python library [svg.path](https://github.com/regebro/svg.path) 7.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse_path`, `Path` with `d`, `length`, `lengths`, `point`, `tangent`, `boundingbox` and the list operations, and the segments `Move`, `Line`, `Close`, `CubicBezier`, `QuadraticBezier` and `Arc` with their own `point`, `tangent`, `length` and `boundingbox`

**Limits:** A segment cannot be changed after it was made, and its coordinates are stored as complex numbers. No `set_smooth_from`, no center and angles of an `Arc`, and no coordinates above 1e50. A length is refused if it needs more than 4 million steps, which happens with an `error` that is too small. Numbers are equal within 1e-9.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build svg.path
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("svg.path")
```

## Tests

4 tests in Blood, and 5250 cases with the same result as the original. The port refused 12 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 20 icons | 1.85 | 0.655 | 2.8 times faster |
| Read and write a path of 500 curves | 7.11 | 0.519 | 14 times faster |
| Bounding boxes of 20 icons | 0.818 | 0.062 | 13 times faster |
| Length of a path with 3 curves | 1.92 | 0.0984 | 19 times faster |
| 101 points on a path that was measured before | 0.14 | 0.296 | 2.1 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
