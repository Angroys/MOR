# vaderSentiment in Blood

Whether a short English text is positive or negative. A port of the Python library [vaderSentiment](https://github.com/cjhutto/vaderSentiment) 3.3.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`SentimentIntensityAnalyzer().polarity_scores` with all rules, the whole lexicon and all emoji

**Limits:** The lexicon is part of the library, so it cannot be changed or replaced. The original makes small letters of the whole text again for each word with a value, so long texts gain more than short ones.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build vaderSentiment
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("vaderSentiment")
```

## Tests

4 tests in Blood, and 2493 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 100 short posts, one by one | 8.19 | 0.65 | 13 times faster |
| One text of 100 sentences | 24.1 | 0.33 | 73 times faster |
| One sentence of 4 words | 0.0244 | 0.00386 | 6.3 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
