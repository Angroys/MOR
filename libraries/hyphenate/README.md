# hyphenate in Blood

Hyphenation of English words. A port of the Python library [hyphenate](https://github.com/jfinkels/hyphenate) 1.1.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`hyphenate_word` with the English patterns and exceptions, and `Hyphenator` for your own

**Limits:** Patterns of your own can only have the letters a to z, dots and digits, and exceptions only a to z and hyphens.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hyphenate
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hyphenate")
```

## Tests

3 tests in Blood, and 2628 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Hyphenate 500 words | 8.11 | 1.95 | 4.2 times faster |
| Hyphenate 17 long words | 0.358 | 0.0639 | 5.6 times faster |
| Load the English patterns | 19.5 | 1.19 | 16 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Public domain, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
