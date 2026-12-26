# pymorton in Blood

Morton codes (Z-order curve) for integers and coordinates. A port of the Python library [pymorton](https://github.com/trevorprater/pymorton) 1.0.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

all public functions: `interleave`, `deinterleave2`, `deinterleave3` and the two for latitude and longitude

**Limits:** One call does so little work that crossing from Python to Blood takes most of the time. `interleave2_many` is an extra that pymorton does not have. The original also prints a usage line on errors.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pymorton
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pymorton")
```

## Tests

4 tests in Blood, and 392 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Interleave 1,000 pairs, one call each | 1.02 | 1 | about the same |
| Split 1,000 codes, one call each | 0.88 | 0.975 | 1.1 times slower |
| Encode 300 coordinates, one call each | 1.57 | 0.542 | 2.9 times faster |
| Interleave 1,000 pairs with the extra batch function | 1.01 | 0.0172 | 59 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
