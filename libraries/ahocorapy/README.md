# ahocorapy in Blood

Finding thousands of keywords in a text at once. A port of the Python library [ahocorapy](https://github.com/abusix/ahocorapy) 1.8.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`KeywordTree` with `add`, `finalize`, `search` and `search_all`, with and without `case_insensitive`

**Limits:** Only `str`, no lists of words. Trees can not be pickled. `search_all` finds everything before it returns. The tree needs memory for its keywords times the number of different characters, and refuses very large ones.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build ahocorapy
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("ahocorapy")
```

## Tests

4 tests in Blood, and 312 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 2,000 keywords in a text of 30 KB | 5.17 | 0.414 | 13 times faster |
| 2 keywords in a line of 41 characters | 0.002 | 0.00448 | 2.2 times slower |
| Build a tree of 2,000 keywords | 77.9 | 2.12 | 37 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
