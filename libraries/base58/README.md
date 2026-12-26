# base58 in Blood

Base58 text, as in Bitcoin addresses. A port of the Python library [base58](https://github.com/keis/base58) 2.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`b58encode` and `b58decode` with the Bitcoin alphabet

**Limits:** No other alphabets, no checksum functions and no `autofix`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build base58
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("base58")
```

## Tests

3 tests in Blood, and 317 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 keys of 32 bytes | 3.81 | 1.07 | 3.6 times faster |
| Decode 500 keys of 32 bytes | 2.57 | 1.28 | 2.0 times faster |
| Encode 4 KB at once | 12.4 | 3.22 | 3.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
