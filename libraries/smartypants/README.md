# smartypants in Blood

Curly quotes, dashes and ellipses for HTML text. A port of the Python library [smartypants](https://github.com/justinmayer/smartypants.py) 2.0.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`smartypants` with all options of `Attr`, the `convert_` functions and `process_escapes`

**Limits:** The list of tags to skip can't be changed. When a quote stands next to a character that is not Latin, Greek, Cyrillic, Armenian, Hebrew, Chinese, Japanese, Korean or common punctuation, the port refuses the text.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build smartypants
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("smartypants")
```

## Tests

3 tests in Blood, and 6249 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| A web page of 9 KB | 0.74 | 0.0211 | 35 times faster |
| 50 short lines | 2.13 | 0.156 | 14 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
