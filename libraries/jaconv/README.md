# jaconv in Blood

Hiragana, katakana, half-width and full-width Japanese text. A port of the Python library [jaconv](https://github.com/ikegami-yukino/jaconv) 0.5.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`hira2kata`, `hira2hkata`, `kata2hira`, `h2z`, `z2h`, `enlarge_smallkana`, `kana2alphabet`, `kata2alphabet`

**Limits:** No `normalize`, `alphabet2kana` or `hiragana2julius`. The gain of the plain conversions is small, because the original uses Python's fast `str.translate`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build jaconv
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("jaconv")
```

## Tests

4 tests in Blood, and 33632 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Katakana to hiragana, 3,600 characters | 0.211 | 0.0693 | 3.0 times faster |
| Half-width to full-width kana | 0.247 | 0.0794 | 3.1 times faster |
| Kana to letters, 1,500 characters | 4.86 | 0.0455 | 107 times faster |
| One short word to katakana | 0.000422 | 0.00282 | 6.7 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
