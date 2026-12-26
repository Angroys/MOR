# semver in Blood

Semantic version numbers. A port of the Python library [semver](https://github.com/python-semver/python-semver) 3.2.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Version`: `parse`, `is_valid`, `compare`, `match`, the operators, the `bump_` methods and `finalize_version`

**Limits:** No `next_version`, `replace`, `is_compatible` or index access, and none of the older functions such as `semver.compare`. `Version(...)` refuses parts that are not valid in a version, which the original accepts. `==` only compares with another `Version`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build semver
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("semver")
```

## Tests

3 tests in Blood, and 5360 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Parse and sort 1,000 tags | 22.9 | 11.4 | 2.0 times faster |
| Parse 1,000 tags and read all parts | 6.99 | 3.33 | 2.1 times faster |
| Compare two versions | 0.00398 | 0.00115 | 3.5 times faster |
| Bump a prerelease | 0.00637 | 0.00468 | 1.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
