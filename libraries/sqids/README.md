# sqids in Blood

Short text for numbers without offensive words, the successor of Hashids. A port of the Python library [sqids](https://sqids.org/python) 0.5.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The `Sqids` class with `encode` and `decode`, any alphabet and the default or an own blocklist

**Limits:** `decode` refuses text that stands for a number above 64 bits. The default blocklist is inside the port and cannot be read from Python.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build sqids
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("sqids")
```

## Tests

3 tests in Blood, and 780 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 500 numbers | 5.48 | 2.06 | 2.7 times faster |
| Decode 500 texts | 3.16 | 1.44 | 2.2 times faster |
| Encode ten numbers in one text | 0.119 | 0.00957 | 12 times faster |
| Make a Sqids object | 0.0157 | 0.013 | 1.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
