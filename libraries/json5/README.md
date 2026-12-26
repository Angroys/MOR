# json5 in Blood

Reading JSON5, which is JSON with comments, names without quotes and trailing commas. A port of the Python library [json5](https://github.com/dpranke/pyjson5) 0.17.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`loads` and `load`, with `encoding`, `strict` and `allow_duplicate_keys`

**Limits:** No `dumps`, no hooks and no `start` or `consume_trailing`. Escapes for surrogates, such as `\ud83d`, and more than 500 levels are refused. Error messages have no position. The original reads text with a general grammar engine, while the port reads each byte once and leaves the last step to Python's `json`, which is written in C.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build json5
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("json5")
```

## Tests

3 tests in Blood, and 6041 cases with the same result as the original. The port refused 17 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read a settings file of 331 characters | 5.51 | 0.014 | 394 times faster |
| Read 4,616 characters of plain JSON | 55.4 | 0.0777 | 713 times faster |
| Read `{a: 1}` | 0.256 | 0.00541 | 47 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
