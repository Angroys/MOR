# word2number in Blood

English number words to numbers. A port of the Python library [word2number](https://github.com/akshaynagpal/w2n) 1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`word_to_num`, with the original's odd results: `one million two thousand` gives 1003002 in both

**Limits:** ASCII text only. The messages of the errors are shorter.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build word2number
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("word2number")
```

## Tests

3 tests in Blood, and 637 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 500 numbers in the millions | 2.51 | 1.19 | 2.1 times faster |
| Read 600 short numbers | 0.709 | 0.874 | 1.2 times slower |
| Read one decimal number | 0.00264 | 0.00164 | 1.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
