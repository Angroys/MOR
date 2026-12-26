# swalign in Blood

Alignment of DNA and protein sequences. A port of the Python library [swalign](https://github.com/mbreese/swalign) 0.3.7 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`LocalAlignment.align` (local, global and full query, with gap runs, decay and wildcards), `NucleotideScoringMatrix`, `ScoringMatrix` and the numbers and cigar texts of an `Alignment`

**Limits:** ASCII letters only. No `dump`, `match` or `verbose` output, no FASTA reader and no scoring classes of your own. A whole score is an int, also where the original gives a float. Scores may differ in the last digits (1e-12).

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build swalign
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("swalign")
```

## Tests

4 tests in Blood, and 341 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Find a read of 158 letters in 300 | 60.5 | 0.54 | 112 times faster |
| Align 5 letters with 8 | 0.0498 | 0.0118 | 4.2 times faster |
| The same with a new scoring matrix | 0.0898 | 0.0919 | about the same |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under BSD-3-Clause, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
