# deuces in Blood

Ranking poker hands of 5 to 7 cards. A port of the Python library [deuces](https://github.com/worldveil/deuces) 0.2.1 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/algorithms.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Evaluator` with `evaluate`, `get_rank_class`, `class_to_string` and `get_five_card_rank_percentage`, and the parts of `Card` that make, name and take apart cards

**Limits:** No `Deck`, `hand_summary`, `LookupTable` or printing of cards. Ranks are computed instead of looked up, so an evaluator is ready at once. `evaluate_many` is an extra that deuces does not have. The library treys is a newer version of deuces and has a port too.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build deuces
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("deuces")
```

## Tests

4 tests in Blood, and 448 cases with the same result as the original. The port refused 1 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| 200 hands of 7 cards | 3.21 | 0.354 | 9.1 times faster |
| 200 hands of 6 cards | 0.875 | 0.23 | 3.8 times faster |
| 200 hands of 5 cards | 0.155 | 0.225 | 1.5 times slower |
| 200 hands of 7 cards with the extra batch function | 2.91 | 0.144 | 20 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
