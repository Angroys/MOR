# jenkspy in Blood

Natural breaks, for example to colour a map. A port of the Python library [jenkspy](https://github.com/mthh/jenkspy) 0.4.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`jenks_breaks`

**Limits:** No `JenksNaturalBreaks` class. Returns Python numbers instead of NumPy ones. The original is written in C.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jenkspy
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jenkspy")
```

## Tests

3 tests in Blood, and 172 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 1,000 values, 6 classes | 4.1 | 4.51 | about the same |
| 1,000 values, 20 classes | 12.5 | 10.3 | 1.2 times faster |
| 20 values, 4 classes | 0.0202 | 0.00688 | 2.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original jenkspy already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
