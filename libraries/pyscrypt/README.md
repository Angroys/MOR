# pyscrypt in Blood

The scrypt function, which turns a password into a key. A port of the Python library [pyscrypt](https://github.com/ricmoo/pyscrypt) 1.6.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`hash`

**Limits:** **Not audited and not constant-time: do not use it for real secrets.** The encrypted file format (`ScryptFile`) and `aesctr` are missing. At most 2 GB of memory. Python's own `hashlib.scrypt` does the same and runs in C.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyscrypt
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyscrypt")
```

## Tests

3 tests in Blood, and 115 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| One key with N=128, r=8 | 130 | 0.279 | 466 times faster |
| Smallest settings, N=2, r=1 | 0.316 | 0.00517 | 61 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
