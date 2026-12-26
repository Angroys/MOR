# roman in Blood

Roman numerals. A port of the Python library [roman](https://github.com/zopefoundation/roman) 5.3.post0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`toRoman` and `fromRoman`, with the same exceptions. `toRomanMany` for a whole list is new

**Limits:** `fromRoman` takes ASCII text only. A single call does so little that the call from Python is most of its time.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build roman
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("roman")
```

## Tests

3 tests in Blood, and 731 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 1,000 numerals, one call each | 2.79 | 1.05 | 2.7 times faster |
| Write 1,000 numerals, one call each | 0.75 | 1.21 | 1.6 times slower |
| Write 1,000 numerals, whole list at once | 0.75 | 0.127 | 5.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under ZPL-2.1, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
