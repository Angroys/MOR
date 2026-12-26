# crccheck in Blood

CRCs of any kind, by name or by parameters, and simple checksums. A port of the Python library [crccheck](https://github.com/MartinScharrer/crccheck) 1.3.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

All CRC classes with their other names, `Crc` with parameters of your own, the sum and XOR checksum classes, `find` and `identify`

**Limits:** CRCs of up to 128 bits and checksums of up to 64 bits, with a polynomial and a first value that fit in the width. All classes are in one module, and there is no command line. For 64 bytes and more the port uses a table of 256 entries, while the original goes bit by bit, so part of the gain comes from the better algorithm.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build crccheck
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("crccheck")
```

## Tests

4 tests in Blood, and 1351 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Crc16Modbus of 100 messages of 20 bytes | 1.69 | 0.187 | 9.0 times faster |
| Crc32 of 10 KB | 10 | 0.0215 | 468 times faster |
| Find which CRC fits a message of 16 bytes | 1.71 | 0.265 | 6.5 times faster |
| Checksum32 of 10 KB | 0.921 | 0.0134 | 69 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
