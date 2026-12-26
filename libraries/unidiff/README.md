# unidiff in Blood

Reading unified diffs, such as the output of `git diff`. A port of the Python library [unidiff](https://github.com/matiasb/python-unidiff) 1.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`PatchSet` with its files, hunks and lines, their counts, modes and flags, and `str` to write the diff back

**Limits:** Reads text, bytes or an open file, not a list of lines. Error messages give the line number instead of its text. Blood reads the diff, and most of the remaining time is Python that makes the `Line` objects.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build unidiff
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("unidiff")
```

## Tests

3 tests in Blood, and 14231 cases with the same result as the original. The port refused 7 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read a diff of 4,705 lines | 11.2 | 5.58 | 2.0 times faster |
| The same with `metadata_only` | 4.04 | 1.2 | 3.4 times faster |
| Read a diff of 12 lines | 0.0292 | 0.0163 | 1.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
