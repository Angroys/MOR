# shortuuid in Blood

Short, readable text for UUIDs. A port of the Python library [shortuuid](https://github.com/skorokithakis/shortuuid) 1.0.13 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The `ShortUUID` class and the functions of the module. `encode` and `decode` run in Blood

**Limits:** ASCII alphabets only. Random numbers and new UUIDs still come from Python. No Django field and no command line tool.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build shortuuid
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("shortuuid")
```

## Tests

3 tests in Blood, and 453 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 UUIDs | 1.78 | 1.18 | 1.5 times faster |
| Decode 500 texts | 4.84 | 1.68 | 2.9 times faster |
| New UUID from a name | 0.00798 | 0.00704 | 1.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
