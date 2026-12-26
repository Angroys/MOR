# crcmod in Blood

Checksums (CRC) with any polynomial of 8 to 64 bits. A port of the Python library [crcmod](http://crcmod.sourceforge.net/) 1.7 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`mkCrcFun`, `Crc`, `mkPredefinedCrcFun`, `PredefinedCrc` and all 41 predefined checks

**Limits:** `generateCode` is missing. The original runs in C as installed, one byte at a time. The port reads eight bytes at a time, so its gain on long data comes from a better method.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build crcmod
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("crcmod")
```

## Tests

3 tests in Blood, and 326 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| CRC-32C of 1 MB | 1.87 | 0.488 | 3.8 times faster |
| XMODEM check of a 1 KB packet | 0.00239 | 0.0021 | 1.1 times faster |
| CRC-32C of 9 bytes | 0.000315 | 0.0015 | 4.8 times slower |
| Make a new check function | 0.201 | 0.0064 | 31 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original crcmod already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
