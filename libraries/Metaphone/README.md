# Metaphone in Blood

Double Metaphone codes, which are the same for words that sound alike. A port of the Python library [Metaphone](https://github.com/oubiwann/metaphone) 0.6 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`doublemetaphone` and its short name `dm`, for text and UTF-8 bytes

**Limits:** The classes `DoubleMetaphone` and `Word` are not there. Accents are removed with Python's own `unicodedata`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build Metaphone
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("Metaphone")
```

## Tests

3 tests in Blood, and 4223 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 138 names and words | 0.702 | 0.196 | 3.6 times faster |
| 160 names with accents | 0.919 | 0.424 | 2.2 times faster |
| A text of 1,100 letters at once | 0.594 | 0.0168 | 35 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
