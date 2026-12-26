# rdp in Blood

Fewer points for a line that looks the same. A port of the Python library [rdp](https://github.com/fhirschmann/rdp) 0.8 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`rdp` with `epsilon`, `algo` and `return_mask`, for lists and NumPy arrays with 2 or 3 numbers per point

**Limits:** No custom distance function and no negative epsilon. With `algo="rec"` it runs the same loop, not a recursion. The original calls NumPy several times for each point, which explains the large gain.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build rdp
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("rdp")
```

## Tests

3 tests in Blood, and 623 cases with the same result as the original. The port refused 6 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 1,000 points in a list, epsilon 1 | 320 | 0.349 | 918 times faster |
| 1,000 points in a NumPy array | 322 | 0.0864 | 3,726 times faster |
| 5 points | 0.192 | 0.00767 | 25 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
