# webcolors in Blood

Colour names and values for the web. A port of the Python library [webcolors](https://github.com/ubernostrum/webcolors) 25.10.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`name_to_hex`, `name_to_rgb`, `hex_to_name`, `hex_to_rgb`, `rgb_to_name`, `rgb_to_hex`, `normalize_hex`, `html5_parse_simple_color` and `html5_parse_legacy_color`

**Limits:** The functions with percentages are not offered. **Most single lookups are slower**, because the call from Python into Blood costs more than the lookup. The gain is in `html5_parse_legacy_color` and in `names_to_rgb`, a function for whole lists that the original does not have.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build webcolors
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("webcolors")
```

## Tests

4 tests in Blood, and 2213 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Look up 1,000 names, one call each | 1.87 | 1.67 | 1.1 times faster |
| Find the names of 1,000 values, one call each | 0.919 | 2.75 | 3.0 times slower |
| Parse 300 old HTML colours | 1.24 | 0.503 | 2.5 times faster |
| Look up 1,000 names, in one call with Blood | 1.75 | 0.485 | 3.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
