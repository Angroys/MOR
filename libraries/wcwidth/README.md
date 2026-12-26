# wcwidth in Blood

How many terminal cells a text takes. A port of the Python library [wcwidth](https://github.com/jquast/wcwidth) 0.9.6 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`wcwidth` and `wcswidth`, also with `n` and `ambiguous_width`

**Limits:** No `wcstwidth`, `width`, wrapping or escape sequences. The original has a compiled part.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build wcwidth
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("wcwidth")
```

## Tests

3 tests in Blood, and 66767 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 500 mixed lines, one call each | 0.098 | 0.861 | 8.8 times slower |
| One text of 10,000 characters | 0.0539 | 0.176 | 3.3 times slower |
| 1,000 single characters | 0.0922 | 1.24 | 13 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original wcwidth already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
