# inflect in Blood

Numbers in words, ordinals, and "a" or "an". A port of the Python library [inflect](https://github.com/jaraco/inflect) 7.6.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`number_to_words` (also with `andword`), `ordinal`, `a` and `an`

**Limits:** **No plurals**, which are the largest part of the library. ASCII text only. `number_to_words` takes no option but `andword`. The original checks the types of all arguments on each call, which is part of the gap.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build inflect
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("inflect")
```

## Tests

3 tests in Blood, and 6466 cases with the same result as the original. The port refused 355 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 numbers below a billion in words | 18.7 | 0.665 | 28 times faster |
| "a" or "an" for 100 words | 3.7 | 0.202 | 18 times faster |
| 200 ordinals such as 21st | 2.1 | 0.119 | 18 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
