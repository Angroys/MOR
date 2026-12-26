# xmltodict in Blood

XML as Python dictionaries. A port of the Python library [xmltodict](https://github.com/martinblech/xmltodict) 1.1.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse` for text and UTF-8 bytes, with `xml_attribs`, `attr_prefix`, `cdata_key` and `strip_whitespace`

**Limits:** No `unparse`, no streaming, no namespaces, no `force_list`, `force_cdata`, comments or `postprocessor`. A DOCTYPE, names with letters outside ASCII, other encodings and more than 400 levels are refused. Errors do not say where the problem is. The original already reads the XML in C (Expat).

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build xmltodict
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("xmltodict")
```

## Tests

5 tests in Blood, and 792 cases with the same result as the original. The port refused 55 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| A catalogue with 500 books | 9.54 | 2.43 | 3.9 times faster |
| Long texts, 100 KB | 0.361 | 0.368 | about the same |
| One small element | 0.00769 | 0.00695 | 1.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original xmltodict already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
