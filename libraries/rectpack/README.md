# rectpack in Blood

Packing rectangles into larger ones, for example to cut boards. A port of the Python library [rectpack](https://github.com/secnot/rectpack) 0.2.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`newPacker` with the five MaxRects methods, all built-in orders and the bin choices BNF, BFF and BBF

**Limits:** Only offline packing: no `Online` mode, no `Global` choice and no Guillotine or Skyline methods. Sizes are `int` or `float` up to 2**26, without `Decimal`. Bins have no `bid`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build rectpack
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("rectpack")
```

## Tests

4 tests in Blood, and 322 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 150 rectangles, default options | 17.8 | 0.588 | 30 times faster |
| 150 rectangles, bottom left, first fit | 16.1 | 0.572 | 28 times faster |
| 6 rectangles | 0.174 | 0.0224 | 7.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
