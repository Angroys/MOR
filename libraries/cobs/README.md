# cobs in Blood

Byte stuffing for serial links (COBS and COBS/R). A port of the Python library [cobs](https://github.com/cmcqueen/cobs-python) 1.2.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode`, `decode`, `encoding_overhead` and `max_encoded_length` of `cobs` and `cobsr`

**Limits:** The original runs in C as installed, and is compared that way.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build cobs
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("cobs")
```

## Tests

3 tests in Blood, and 926 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode a packet of 1,000 bytes | 0.00107 | 0.00224 | 2.1 times slower |
| Decode it | 0.000672 | 0.00188 | 2.8 times slower |
| Encode 1 MB with many zeros | 2.85 | 4.7 | 1.6 times slower |
| Encode 4 bytes | 9.78e-05 | 0.00183 | 19 times slower |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original cobs already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
