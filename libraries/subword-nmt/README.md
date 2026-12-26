# subword-nmt in Blood

Word pieces for translation models (BPE). A port of the Python library [subword-nmt](https://github.com/rsennrich/subword-nmt) 0.3.8 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`apply_bpe.BPE` with `segment`, `segment_tokens` and `process_line`, for both versions of the codes file

**Limits:** No learning of new codes, no vocabulary, no glossaries and no dropout. A wrong line in the codes raises `ValueError`, where the original ends the program. The original remembers the words it has seen, which makes repeated words fast. The port splits each word again.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build subword-nmt
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("subword-nmt")
```

## Tests

4 tests in Blood, and 601 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Split 1,000 words, first time | 8.41 | 0.201 | 42 times faster |
| Split the same 1,000 words again | 1.22 | 0.213 | 5.8 times faster |
| Split one known word | 0.00107 | 0.00259 | 2.4 times slower |
| Load 1,000 merges | 0.814 | 0.451 | 1.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
