# pyteomics in Blood

Peptide masses and protein digestion. A port of the Python library [pyteomics](https://github.com/levitsky/pyteomics) 5.0.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`mass.fast_mass` with ion types and charges, and `parser.cleave`, `icleave`, `xcleave` and `num_sites` with all rules of `expasy_rules`

**Limits:** One-letter sequences only. Of your own rules, only simple ones work: one residue with fixed text before and after it. The `psims_rules` names, your own mass tables, modifications, file formats and everything else are missing. The original remembers earlier results of `cleave`, and the port does not. Masses may differ in the last digits (1e-13), because newer Python versions add numbers differently.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pyteomics
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pyteomics")
```

## Tests

4 tests in Blood, and 1415 cases with the same result as the original. The port refused 6 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Digest 20 new proteins with trypsin | 1.96 | 0.83 | 2.4 times faster |
| Semi-specific digestion of a new protein | 0.154 | 0.0925 | 1.7 times faster |
| Masses of 500 peptides, one call each | 0.742 | 0.999 | 1.3 times slower |
| Digest the same protein again | 0.000512 | 0.0203 | 40 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Apache-2.0, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
