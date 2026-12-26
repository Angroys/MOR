# varint in Blood

Whole numbers in as few bytes as needed, as in Protocol Buffers. A port of the Python library [varint](https://github.com/fmoo/python-varint) 1.0.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode` and `decode_bytes`, with numbers of any size

**Limits:** No `decode_stream`. A negative number raises a ValueError, while the original never returns.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build varint
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("varint")
```

## Tests

4 tests in Blood, and 521 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 numbers of up to 28 bits | 0.29 | 0.377 | 1.3 times slower |
| Decode 500 numbers of up to 28 bits | 0.332 | 0.335 | about the same |
| Encode 500 numbers of 64 bits | 1.16 | 0.961 | 1.2 times faster |
| Decode 500 numbers of 64 bits | 1.09 | 0.789 | 1.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
