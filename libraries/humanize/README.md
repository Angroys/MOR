# humanize in Blood

Numbers that people can read, such as `1.2 million`. A port of the Python library [humanize](https://github.com/python-humanize/humanize) 4.17.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`naturalsize`, `intcomma`, `intword`, `ordinal` and `apnumber`

**Limits:** English only. No dates and times, `fractional`, `scientific`, `metric` or `clamp`. Formats must look like `%.1f`. Checking the type of a value and the ten words of `apnumber` stay in Python. It is not faster than the original, because each call from Python costs more than the short work it does.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build humanize
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("humanize")
```

## Tests

3 tests in Blood, and 7169 cases with the same result as the original. The port refused 19 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| naturalsize of 500 sizes | 1.46 | 1.61 | 1.1 times slower |
| intword of 500 numbers | 1.27 | 1.63 | 1.3 times slower |
| intcomma of 500 numbers | 0.88 | 0.964 | about the same |
| ordinal of 500 numbers | 0.683 | 1 | 1.5 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
