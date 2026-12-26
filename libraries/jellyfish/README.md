# jellyfish in Blood

Text distances and phonetic codes. A port of the Python library [jellyfish](https://codeberg.org/jpt/jellyfish) 1.3.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

Levenshtein, Damerau-Levenshtein, Hamming, Jaro and Jaro-Winkler, Soundex, NYSIIS, Metaphone and match rating

**Limits:** No `jaccard_similarity`. The distances take Latin, Greek and Cyrillic letters, the phonetic codes ASCII. The original is compiled Rust.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jellyfish
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jellyfish")
```

## Tests

4 tests in Blood, and 26154 cases with the same result as the original. The port refused 22 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Levenshtein for 375 pairs of names | 0.344 | 0.758 | 2.2 times slower |
| Jaro-Winkler for 375 pairs of names | 0.219 | 0.807 | 3.7 times slower |
| Metaphone for 76 names | 0.0251 | 0.154 | 6.1 times slower |
| Levenshtein for two texts of 500 characters | 1.71 | 0.473 | 3.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original jellyfish already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
