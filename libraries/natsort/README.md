# natsort in Blood

Natural sort order, with a2 before a10. A port of the Python library [natsort](https://github.com/SethMMorton/natsort) 8.4.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`natsorted` and `index_natsorted` for text, with `key`, `reverse` and `ns.IGNORECASE`

**Limits:** Text only, up to 4,300 characters each. No floats, signs, paths or locale. Measured without the optional `fastnumbers` package.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build natsort
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("natsort")
```

## Tests

3 tests in Blood, and 2872 cases with the same result as the original. The port refused 40 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Sort 5,000 file names | 38.1 | 3.51 | 11 times faster |
| Sort 5,000 words without numbers | 20.8 | 1.76 | 12 times faster |
| Sort 5 names | 0.0749 | 0.00515 | 15 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
