# pyjarowinkler in Blood

Jaro and Jaro-Winkler similarity of two texts. A port of the Python library [pyjarowinkler](https://github.com/nap/jaro-winkler-distance) 3.2.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`get_jaro_similarity`, `get_jaro_distance`, `get_jaro_winkler_similarity` and `get_jaro_winkler_distance`, with `scaling`, `decimals`, `norm_case` and `norm_utf8`

**Limits:** `norm_ambiguous` is not covered. Case folding and NFC for `norm_case` and `norm_utf8` are Python's own.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyjarowinkler
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyjarowinkler")
```

## Tests

3 tests in Blood, and 2556 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Compare 560 pairs of names | 2.75 | 1.75 | 1.6 times faster |
| Compare 39 pairs of sentences of 100 letters | 1.42 | 0.201 | 7.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
