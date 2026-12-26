# braceexpand in Blood

Brace expansion as in Bash, such as `{1..3}` or `{a,b}`. A port of the Python library [braceexpand](https://github.com/trendels/braceexpand) 0.1.7 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`braceexpand`, with and without `escape`

**Limits:** The original makes one string after the other, and the port makes all of them at once, so taking only the first few of a very large expansion is slower. It refuses more than 20 million strings and numbers over 18 digits.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build braceexpand
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("braceexpand")
```

## Tests

4 tests in Blood, and 3100 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Expand 240 host names | 1.09 | 0.0617 | 18 times faster |
| Expand 100,000 numbers | 182 | 24.5 | 7.4 times faster |
| Expand `a{b,c}` | 0.0101 | 0.00378 | 2.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
