# treys in Blood

Ranking poker hands of 5 to 7 cards. A port of the Python library [treys](https://github.com/ihendley/treys) 0.1.8 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Evaluator`, `PLOEvaluator` and the parts of `Card` that make and name cards

**Limits:** No `Deck`, `hand_summary` or coloured cards. Ranks are computed instead of looked up, so an evaluator is ready at once. `evaluate_many` is an extra that treys does not have.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build treys
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("treys")
```

## Tests

4 tests in Blood, and 418 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 hands of 7 cards | 2.67 | 0.701 | 3.8 times faster |
| 200 hands of 5 cards | 0.153 | 0.554 | 3.6 times slower |
| 200 Omaha hands | 10.6 | 1.09 | 9.7 times faster |
| 200 hands of 7 cards with the extra batch function | 2.66 | 0.172 | 15 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
