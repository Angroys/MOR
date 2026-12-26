# pyphonetics in Blood

Soundex, Metaphone and four more codes for words that sound alike. A port of the Python library [pyphonetics](https://github.com/Lilykos/pyphonetics) 0.5.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Soundex`, `RefinedSoundex`, `FuzzySoundex`, `Metaphone`, `MatchingRatingApproach` and `Lein`, with `phonetics`, `sounds_like` and `distance`

**Limits:** ASCII words only, because the original turns other letters into ASCII with a separate library.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyphonetics
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyphonetics")
```

## Tests

3 tests in Blood, and 8664 cases with the same result as the original. The port refused 6 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Soundex of 61 names | 0.231 | 0.125 | 1.8 times faster |
| Metaphone of 61 names | 1.44 | 0.181 | 8.0 times faster |
| Fuzzy Soundex of 61 names | 0.933 | 0.133 | 7.0 times faster |
| Soundex distance of 60 pairs | 0.894 | 0.132 | 6.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
