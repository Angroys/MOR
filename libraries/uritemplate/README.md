# uritemplate in Blood

URI templates of RFC 6570, filled with values. A port of the Python library [uritemplate](https://github.com/python-hyper/uritemplate) 4.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`expand`, `partial`, `variables` and `URITemplate`, with all operators, prefixes, defaults and lists of pairs

**Limits:** Values must be plain Python types: text, numbers below 2^60, booleans, None, lists, tuples and dictionaries with text as keys. Lists inside lists, bytes and lone surrogates are not covered. `variables` returns a list instead of an ordered set, and there are no `URIVariable` objects.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build uritemplate
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("uritemplate")
```

## Tests

3 tests in Blood, and 3261 cases with the same result as the original. The port refused 7 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Fill 4 templates of a web API | 0.175 | 0.0207 | 8.4 times faster |
| Fill one parsed template 100 times | 2.16 | 0.471 | 4.6 times faster |
| Names of the variables in 4 templates | 0.049 | 0.0112 | 4.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause or Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
