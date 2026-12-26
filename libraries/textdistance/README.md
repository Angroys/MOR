# textdistance in Blood

Similarity of texts. A port of the Python library [textdistance](https://github.com/life4/textdistance) 4.6.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

Jaccard, Sorensen-Dice, overlap, cosine, bag, longest common subsequence and substring, Ratcliff-Obershelp, Needleman-Wunsch, Smith-Waterman and Gotoh

**Limits:** Two texts, compared by single characters. No q-grams, sets or own comparison functions. The edit distances and the compression methods are missing. From 200 characters on, the substring gain is mostly from a better method.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build textdistance
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("textdistance")
```

## Tests

3 tests in Blood, and 21750 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Jaccard for 100 pairs of words | 1.44 | 0.297 | 4.8 times faster |
| Ratcliff-Obershelp for 100 pairs | 3.01 | 0.323 | 9.3 times faster |
| Needleman-Wunsch for 100 pairs | 9.09 | 0.363 | 25 times faster |
| Longest common subsequence of two texts of 170 characters | 24.1 | 0.0497 | 485 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
