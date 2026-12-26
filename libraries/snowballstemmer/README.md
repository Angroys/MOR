# snowballstemmer in Blood

Word stems for search. A port of the Python library [snowballstemmer](https://github.com/snowballstem/snowball) 3.2.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

The English stemmer: `stemWord` and `stemWords`

**Limits:** English only, without the other languages of the library. Measured without the optional `PyStemmer` package, which is written in C.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build snowballstemmer
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("snowballstemmer")
```

## Tests

3 tests in Blood, and 110311 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Stem a list of 1000 words | 116 | 0.573 | 203 times faster |
| Stem 1000 words, one call each | 118 | 2.83 | 42 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
