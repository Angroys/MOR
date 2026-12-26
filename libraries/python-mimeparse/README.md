# python-mimeparse in Blood

HTTP Accept headers and the best media type for them. A port of the Python library [python-mimeparse](https://github.com/falconry/python-mimeparse) 2.0.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`best_match`, `quality`, `quality_parsed`, `quality_and_fitness_parsed`, `parse_media_range` and `parse_mime_type`

**Limits:** Parameter names must be ASCII, and so must the text of a `q` value. Lone surrogates are not covered. Ranges that are already parsed must be plain tuples of texts and a dictionary of texts, as `parse_media_range` returns them.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build python-mimeparse
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("python-mimeparse")
```

## Tests

3 tests in Blood, and 1989 cases with the same result as the original. The port refused 27 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Best of 3 types for a browser's Accept header | 0.0313 | 0.00684 | 4.6 times faster |
| Best of 3 types for 4 headers | 0.083 | 0.0201 | 4.1 times faster |
| Quality of 5 types | 0.113 | 0.0266 | 4.3 times faster |
| Parse one media range | 0.00365 | 0.00331 | 1.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
