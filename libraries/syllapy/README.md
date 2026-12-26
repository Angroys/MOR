# syllapy in Blood

Counting the syllables of English words. A port of the Python library [syllapy](https://github.com/mholtzscher/syllapy) 0.8.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`count` with the known words of the original

**Limits:** `WORD_DICT` can not be changed.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build syllapy
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("syllapy")
```

## Tests

3 tests in Blood, and 12023 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Count the syllables of 88 words of a text | 0.106 | 0.0882 | 1.2 times faster |
| Count 500 words that are not in the list | 1.24 | 0.465 | 2.7 times faster |
| Count 120 words with hyphens | 0.479 | 0.121 | 3.9 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
