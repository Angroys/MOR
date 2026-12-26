# pathspec in Blood

Matching paths with .gitignore patterns. A port of the Python library [pathspec](https://github.com/cpburnz/python-pathspec) 1.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`GitIgnoreSpec.from_lines`, `match_file` and `match_files`

**Limits:** Only gitignore patterns with Git's own behavior, not the basic `PathSpec`, and no walking of folders. `match_files` checks all paths at once and is much faster than `match_file` in a loop, which reads the patterns again on each call. The original was measured with its standard backend, without `re2` or `hyperscan`. Paths with a line break are refused.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pathspec
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pathspec")
```

## Tests

3 tests in Blood, and 1281 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Match 2,000 paths with 19 lines | 11.1 | 2.77 | 4.0 times faster |
| Match one path with 19 lines | 0.00618 | 0.0108 | 1.8 times slower |
| Read the 19 lines | 0.137 | 0.0125 | 11 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MPL-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
