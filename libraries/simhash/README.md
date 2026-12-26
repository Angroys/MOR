# simhash in Blood

Fingerprints that show which texts are nearly the same. A port of the Python library [simhash](https://github.com/1e0ng/simhash) 2.1.2 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/text.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Simhash` of a text, of a list of features or of features with weights, with 8 to 128 bits, and `distance`

**Limits:** No `SimhashIndex`, no other pattern (`reg`) or `hashfunc`, and only whole weights from 0 to 2^32 - 1. It refuses letters newer than Unicode 14 and the few texts where the lower case of a Greek capital sigma is unclear.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build simhash
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("simhash")
```

## Tests

4 tests in Blood, and 455 cases with the same result as the original. The port refused 4 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Fingerprint 10 texts of 200 words | 11.8 | 1.16 | 10 times faster |
| Fingerprint a text of 2000 words in many scripts | 10.9 | 1.49 | 7.3 times faster |
| Fingerprint 10 lists of 150 features | 2.4 | 0.578 | 4.2 times faster |
| Compare 399 pairs of fingerprints | 0.97 | 0.44 | 2.2 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original simhash already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
