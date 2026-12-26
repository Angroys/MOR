# pyDes in Blood

The old ciphers DES and Triple DES. A port of the Python library [pyDes](https://pypi.org/project/pyDes/) 2.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The classes `des` and `triple_des` in ECB and CBC mode, with both kinds of padding

**Limits:** **Not audited and not constant-time: do not use it for real secrets.** DES itself is broken, so it is only for old data. The pad character must be one byte, and text must be ASCII.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyDes
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyDes")
```

## Tests

3 tests in Blood, and 360 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encrypt 1 KB with DES in CBC mode | 33.7 | 0.0157 | 2,144 times faster |
| Encrypt 8 bytes with Triple DES | 0.756 | 0.00286 | 265 times faster |
| Set up a DES key | 0.0619 | 0.00348 | 18 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
