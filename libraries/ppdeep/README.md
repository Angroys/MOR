# ppdeep in Blood

Fuzzy hashes that show how alike two files are, compatible with ssdeep. A port of the Python library [ppdeep](https://github.com/elceef/ppdeep) 20260221 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`hash`, `hash_from_file` and `compare`, which is the whole library

**Limits:** `hash_from_file` reads the whole file into memory. `compare` finds common parts with a better method.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build ppdeep
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("ppdeep")
```

## Tests

3 tests in Blood, and 391 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Hash 50 KB | 38.3 | 0.502 | 76 times faster |
| Compare two hashes | 2.28 | 0.011 | 208 times faster |
| Hash 100 bytes | 0.0472 | 0.00234 | 20 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
