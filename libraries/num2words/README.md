# num2words in Blood

Numbers written as words. A port of the Python library [num2words](https://github.com/savoirfairelinux/num2words) 0.5.14 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`num2words` in English for cardinals, ordinals, ordinal numbers and years, from int, float or whole-number text

**Limits:** English only. No currency, no `Decimal`, no extra options, and floats only up to 2**53 with at most 17 decimal places.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build num2words
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("num2words")
```

## Tests

3 tests in Blood, and 2650 cases with the same result as the original. The port refused 12 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 numbers below a billion | 20.9 | 0.699 | 30 times faster |
| 200 ordinals | 20.8 | 0.699 | 30 times faster |
| The number 7 | 0.00908 | 0.00336 | 2.7 times faster |
| The float 3.14 | 0.0341 | 0.00393 | 8.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under LGPL-2.1, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
