# pyquaternion in Blood

Rotations in space with quaternions. A port of the Python library [pyquaternion](https://github.com/KieranWynn/pyquaternion) 0.9.9 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The class `Quaternion`: arithmetic, powers, `rotate`, `slerp`, `exp`, `log`, matrices, axis, angle and yaw, pitch and roll

**Limits:** No `derivative`, `integrate`, `random`, `exp_map`, `log_map` or `sym_distance`. `q` and `elements` are copies, so changing them does not change the quaternion. Results may differ in the last digits (1e-12). The original builds small NumPy arrays for each step, which is slow for four numbers.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyquaternion
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyquaternion")
```

## Tests

4 tests in Blood, and 1292 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Rotate 300 vectors one by one | 9.71 | 0.835 | 12 times faster |
| 100 steps between two rotations | 2.53 | 0.485 | 5.2 times faster |
| One multiplication | 0.00929 | 0.00421 | 2.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
