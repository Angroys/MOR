# budoux in Blood

Line breaks between phrases for Japanese, Chinese and Thai. A port of the Python library [budoux](https://github.com/google/budoux) 0.11.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Parser` with `parse` and `parse_boundaries`, your own models, and the four parsers for Japanese, simplified and traditional Chinese and Thai with the models of the original

**Limits:** No HTML and no command line. The scores of your own model must be whole numbers. The combining marks are those of Unicode 14, as in Python 3.11. The port looks up each run of characters once and not for each weight, which is a part of its gain.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build budoux
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("budoux")
```

## Tests

3 tests in Blood, and 5845 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Split 8 Japanese sentences | 0.382 | 0.0328 | 12 times faster |
| Split 3 Chinese paragraphs | 0.258 | 0.0189 | 14 times faster |
| Split a Japanese text of 1,740 characters | 4.26 | 0.111 | 38 times faster |
| Make a parser from a model | 0.0443 | 0.602 | 14 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
