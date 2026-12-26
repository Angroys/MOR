# asciichartpy in Blood

Line charts in the terminal. A port of the Python library [asciichartpy](https://github.com/kroitor/asciichart) 1.5.25 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`plot` with all its settings, and the colours

**Limits:** `format` must hold one number such as `{:8.2f}`, with ASCII text around it. Refuses values of 2 ** 53 or more, a negative `height`, an `offset` below 1 and charts of 100 million characters or more.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build asciichartpy
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("asciichartpy")
```

## Tests

3 tests in Blood, and 816 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 120 points, 15 rows high | 0.247 | 0.0337 | 7.3 times faster |
| 4 series of 200 points, 30 rows, colours | 1.38 | 0.151 | 9.2 times faster |
| 2 points | 0.00961 | 0.0154 | 1.6 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
