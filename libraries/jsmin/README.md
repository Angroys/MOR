# jsmin in Blood

Making JavaScript files smaller. A port of the Python library [jsmin](https://github.com/tikitu/jsmin) 3.0.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`jsmin`, also with `quote_chars`

**Limits:** No `JavascriptMinify` class for streams. A block comment without an end raises an error, where the original never returns.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jsmin
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jsmin")
```

## Tests

3 tests in Blood, and 1868 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Minify a 32 KB script | 5.68 | 0.145 | 39 times faster |
| Minify one short line | 0.00784 | 0.00284 | 2.8 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
