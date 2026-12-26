# py3dbp in Blood

Packing boxes into bins in three dimensions. A port of the Python library [py3dbp](https://github.com/enzoruiz/3dbinpacking) 1.1.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Packer.pack` with all its options, and `Bin` and `Item` with their volumes, weights and `string`

**Limits:** `Bin.put_item` and `Packer.pack_to_bin` can not be called on their own. Sizes must stay below 2,147,483,648 units of the last decimal, which is 2,147,483 with the usual three decimals, and there can be 9 decimals at most.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build py3dbp
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("py3dbp")
```

## Tests

3 tests in Blood, and 293 cases with the same result as the original. The port refused 26 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Pack an order of 40 boxes into 4 bins | 59 | 0.615 | 96 times faster |
| Pack the 9 boxes of the README into 7 bins | 3.29 | 0.185 | 18 times faster |
| Pack 150 boxes into a crate | 1,106 | 4.35 | 254 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
