# titlecase in Blood

Headlines in title case. A port of the Python library [titlecase](https://github.com/ppannuto/python-titlecase) 2.4.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`titlecase` with `small_first_last` and `preserve_blank_lines`

**Limits:** ASCII text only. No callback and no own list of small words. Compared with the `regex` package installed, which the original uses if it is there.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build titlecase
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("titlecase")
```

## Tests

3 tests in Blood, and 8070 cases with the same result as the original. The port refused 279 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 100 headlines, one call each | 9.77 | 0.289 | 34 times faster |
| The same as one text | 10.7 | 0.0797 | 135 times faster |
| One word | 0.026 | 0.00229 | 11 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
