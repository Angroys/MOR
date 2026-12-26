# lzstring in Blood

Compression of text into text, such as for links and browser storage. A port of the Python library [lzstring](https://github.com/gkovacs/lz-string-python) 1.0.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

All functions of the class `LZString`

**Limits:** `decompressFromUTF16` always fails, as it does in lzstring 1.0.4, because of a mistake there.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build lzstring
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("lzstring")
```

## Tests

3 tests in Blood, and 1112 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Compress 8 KB of JSON to Base64 | 3.61 | 0.128 | 28 times faster |
| Read it back | 11.8 | 0.0781 | 151 times faster |
| Compress 11 characters | 0.0196 | 0.00456 | 4.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
