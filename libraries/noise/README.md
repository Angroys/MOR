# noise in Blood

Perlin and simplex noise. A port of the Python library [noise](https://github.com/caseman/noise) 1.2.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`pnoise1`, `pnoise2`, `pnoise3`, `snoise2`, `snoise3` and `snoise4` with all their options

**Limits:** **Slower for single points.** The original is written in C, and a call from Python into Blood costs more than a call into a C extension. `snoise2_grid` computes a whole grid in one call, which the original does not have. Refuses input for which the C code reads outside its table or overflows, such as coordinates of 1e9 or more or a `repeat` of 0. `snoise4` differs on purpose when it gets a `lacunarity`: noise 1.2.2 then writes to a random address and can crash, and the port follows the corrected code on GitHub. That case is not compared. The shader helpers are not included. **On Macs with Apple silicon** the original rounds differently, because its C code is compiled with fused multiply-add there. Its results then differ from the port's, usually in the last digits but by up to 0.2 in extreme cases. The port gives the same values on every computer. `run.py test noise` passes there only with the original built by `CFLAGS="-O3 -ffp-contract=off" pip install --no-binary noise noise==1.2.2`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build noise
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("noise")
```

## Tests

3 tests in Blood, and 16542 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Simplex noise in 2D for 1,000 points, one call each | 0.115 | 1.97 | 17 times slower |
| Perlin noise in 2D with 8 octaves, 1,000 points | 0.468 | 2.38 | 5.1 times slower |
| A 128 x 128 grid with 4 octaves, in one call with Blood | 5.23 | 2.36 | 2.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original noise already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
