# jamo in Blood

Hangul syllables to letters and back. A port of the Python library [jamo](https://github.com/JDongian/python-jamo) 0.4.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`h2j`, `j2h`, `j2hcj`, `hcj2j` and their long names

**Limits:** The small `is_...` and `get_jamo_class` tests are not included. Errors do not print to stderr.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jamo
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jamo")
```

## Tests

3 tests in Blood, and 7177 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Split 4,000 syllables | 2.95 | 0.128 | 23 times faster |
| Letters to compatibility letters | 20.1 | 0.166 | 122 times faster |
| Join 1,000 syllables, one call each | 8.67 | 1 | 8.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
