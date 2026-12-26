# chemparse in Blood

Chemical formulas as amounts per element. A port of the Python library [chemparse](https://github.com/gmboyer/chemparse) 0.3.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse_formula` with fractions, exponents, charges, square brackets and nested parentheses

**Limits:** No digits of other scripts, and at most 200 nested parentheses. Every error is a `ValueError`. The gain on long formulas comes mostly from not copying the rest of the text after each element.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build chemparse
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("chemparse")
```

## Tests

4 tests in Blood, and 711 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Parse 300 simple formulas | 7.13 | 1.37 | 5.2 times faster |
| Parse 200 formulas with groups | 9.91 | 1.01 | 9.9 times faster |
| Parse one formula of 300 elements | 3.77 | 0.0285 | 132 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
