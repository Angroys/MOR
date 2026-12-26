# inflection in Blood

Plurals, CamelCase, snake_case, titles and slugs, as in Ruby on Rails. A port of the Python library [inflection](https://github.com/jpvanhal/inflection) 0.6.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

All functions of the library

**Limits:** ASCII text without line breaks, except in `parameterize` and `transliterate`, which use Python's own `unicodedata` for accents. The separator of `parameterize` is at most one sign.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build inflection
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("inflection")
```

## Tests

4 tests in Blood, and 9043 cases with the same result as the original. The port refused 439 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Pluralize 444 words | 8.33 | 1.05 | 7.9 times faster |
| Singularize 444 words | 10.8 | 1.1 | 9.8 times faster |
| Turn 360 names into snake_case | 1.91 | 0.754 | 2.5 times faster |
| Turn 360 names into CamelCase | 0.677 | 0.737 | about the same |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
