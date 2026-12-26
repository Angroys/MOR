# pyaes in Blood

AES encryption without other packages. A port of the Python library [pyaes](https://github.com/ricmoo/pyaes) 1.6.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`AES`, `Counter` and the five modes of operation: ECB, CBC, CFB, OFB and CTR

**Limits:** **Not audited and not constant-time: do not use it for real secrets.** `Encrypter`, `Decrypter`, the stream functions and the padding functions are missing. A counter with own changes is refused, and so is decryption in CFB mode with segments above 16 bytes, which fails in pyaes.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyaes
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyaes")
```

## Tests

4 tests in Blood, and 198 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| CTR mode, 16 KB with a 256-bit key | 43.1 | 0.122 | 353 times faster |
| CBC mode, 4 KB, one call per block | 12.1 | 0.7 | 17 times faster |
| CFB mode, 16 bytes in segments of one byte | 0.884 | 0.00953 | 93 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
