# filetype in Blood

The type of a file from its first bytes. A port of the Python library [filetype](https://github.com/h2non/filetype.py) 1.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`guess`, `guess_mime`, `guess_extension`, `match`, `get_type`, the `image_match` and `is_image` families for all groups and all 79 file types, from bytes, paths and files

**Limits:** No own types: `add_type` and the second argument of `match` are missing. Data with more than 900 Zstandard frames that hold no data is refused, where the original fails with a RecursionError.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build filetype
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("filetype")
```

## Tests

4 tests in Blood, and 526 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Types of 7 different files | 0.134 | 0.0107 | 12 times faster |
| A JPEG image | 0.00162 | 0.0013 | 1.2 times faster |
| A text file, which matches no type | 0.031 | 0.00158 | 20 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
