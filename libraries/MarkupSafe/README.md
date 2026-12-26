# MarkupSafe in Blood

Escaping text for HTML. A port of the Python library [MarkupSafe](https://github.com/pallets/markupsafe) 3.0.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`escape`, `escape_silent` and `Markup.striptags`

**Limits:** The original is already written in C, so this port is not faster on short texts. `Markup` only marks the text: it has no escaping string methods or operators. `striptags` refuses text with entities such as `&amp;`, and lone surrogates are refused.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build MarkupSafe
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("MarkupSafe")
```

## Tests

3 tests in Blood, and 468 cases with the same result as the original. The port refused 43 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Escape a 12 KB page | 0.0473 | 0.0821 | 1.7 times slower |
| Escape 500 short names | 0.333 | 0.996 | 3.0 times slower |
| Escape 20 KB without special characters | 0.0245 | 0.0544 | 2.2 times slower |
| Strip the tags of a 12 KB page | 0.347 | 0.0295 | 12 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original MarkupSafe already uses compiled code, and that is what the port was compared with.

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
