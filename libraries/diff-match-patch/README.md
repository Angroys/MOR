# diff-match-patch in Blood

Finding the differences between two texts, character by character. A port of the Python library [diff-match-patch](https://github.com/diff-match-patch-python/diff-match-patch) 20241021 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`diff_main`, `diff_cleanupSemantic`, `diff_cleanupEfficiency` and `diff_levenshtein`, with `Diff_Timeout` and `Diff_EditCost`

**Limits:** No matching and no patches. Both stop looking for a better diff after `Diff_Timeout`, one second unless you change it, so for large texts the slower original can return a coarser diff. The tests set no time limit or one that neither reaches. Texts of more than 600,000 lines are refused. For two equal or very short texts the original is faster, because a call to Blood costs more than the work. Overlaps between edits are found with another method, which stays fast for repeated text.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build diff-match-patch
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("diff-match-patch")
```

## Tests

4 tests in Blood, and 7832 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Compare two texts of 6,752 characters | 14.5 | 0.864 | 17 times faster |
| Semantic cleanup of 209 parts | 0.441 | 0.164 | 2.7 times faster |
| Compare two short sentences | 0.089 | 0.0112 | 8.0 times faster |
| Compare two equal words | 0.000356 | 0.00524 | 15 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
