# sacrebleu in Blood

Scoring translations against references with BLEU. A port of the Python library [sacrebleu](https://github.com/mjpost/sacrebleu) 2.6.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`corpus_bleu`, `sentence_bleu` and `raw_corpus_bleu` with all smoothing methods, for the tokenizers `13a` (the default) and `none`

**Limits:** No chrF, TER, confidence intervals, signatures or test sets, and none of the tokenizers for Chinese, Japanese and Korean. Does not warn about text that looks tokenized. A segment may have up to 65,534 different words in its references.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build sacrebleu
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("sacrebleu")
```

## Tests

4 tests in Blood, and 1441 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 300 sentences, one reference each | 76.9 | 3.53 | 22 times faster |
| 300 sentences, two references, small letters | 118 | 5.62 | 21 times faster |
| One sentence | 0.283 | 0.0236 | 12 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
