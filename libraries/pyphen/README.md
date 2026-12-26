# pyphen in Blood

Hyphenation. A port of the Python library [pyphen](https://github.com/Kozea/Pyphen) 0.19.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Pyphen` with `positions`, `iterate`, `wrap` and `inserted`

**Limits:** Includes the American English patterns. Other dictionaries work from a file, except those that change the spelling at a hyphen, such as Hungarian. The original remembers words, so a repeated word costs it little.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyphen
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyphen")
```

## Tests

3 tests in Blood, and 8490 cases with the same result as the original. The port refused 11 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Hyphenate 500 words, seen for the first time | 12.7 | 2.2 | 5.8 times faster |
| The same words again | 0.855 | 1.94 | 2.3 times slower |
| Load the dictionary | 66.7 | 19.9 | 3.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under GPL-2.0-or-later, LGPL-2.1-or-later or MPL-1.1, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
