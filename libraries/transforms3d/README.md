# transforms3d in Blood

Converting rotations between angles, matrices and quaternions. A port of the Python library [transforms3d](https://github.com/matthew-brett/transforms3d) 0.4.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`euler2mat`, `mat2euler`, `euler2quat`, `quat2euler`, `quat2mat`, `qmult`, `rotate_vector`, `axangle2mat`, `axangle2quat` and `quat2axangle`, for all 24 axis orders

**Limits:** No `mat2quat` and `mat2axangle`, no affine matrices, zooms, shears or reflections. Axes only as a name. Results may differ in the last digits (1e-12).

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build transforms3d
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("transforms3d")
```

## Tests

3 tests in Blood, and 753 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 300 angles to matrices, one by one | 1.26 | 1.16 | about the same |
| 300 quaternions to angles | 2.48 | 1.29 | 1.9 times faster |
| Rotate a vector by 300 quaternions | 5.39 | 1.75 | 3.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-2-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
