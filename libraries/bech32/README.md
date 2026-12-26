# bech32 in Blood

Bech32 text and segwit addresses, as in Bitcoin. A port of the Python library [bech32](https://github.com/fiatjaf/bech32) 1.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode`, `decode`, `bech32_encode`, `bech32_decode` and `convertbits`

**Limits:** The prefix must be ASCII. `convertbits` takes groups of 1 to 8 bits. Values must be a list, tuple, range or bytes, not an iterator. No Bech32m, like the original.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build bech32
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("bech32")
```

## Tests

4 tests in Blood, and 757 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Decode 100 segwit addresses | 4.19 | 0.264 | 16 times faster |
| Encode 100 segwit addresses | 8.16 | 0.322 | 25 times faster |
| Decode one short text | 0.00809 | 0.00181 | 4.5 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
