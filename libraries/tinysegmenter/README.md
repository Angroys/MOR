# tinysegmenter in Blood

Splitting Japanese text into words without a dictionary. A port of the Python library [tinysegmenter](https://github.com/SamuraiT/tinysegmenter) 0.4 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/nlp.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`TinySegmenter` with `tokenize`

**Limits:** The port adds the small tables of weights together beforehand and looks each character up once, which is a part of its gain.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build tinysegmenter
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("tinysegmenter")
```

## Tests

3 tests in Blood, and 2523 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Split 15 sentences | 4.37 | 0.0763 | 57 times faster |
| Split 6 paragraphs | 4.48 | 0.0559 | 80 times faster |
| Split a text of 3,650 characters | 44.9 | 0.384 | 117 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
