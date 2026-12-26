# python-ulid in Blood

Sortable unique identifiers (ULID). A port of the Python library [python-ulid](https://github.com/mdomke/python-ulid) 4.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode` and `decode` of `ulid.base32`, and a `ULID` class that reads, writes and compares existing values

**Limits:** It does not make new ULIDs, so there is no clock, randomness or monotonic policy. No Pydantic support, and a `ULID` can be compared only with another `ULID`.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build python-ulid
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("python-ulid")
```

## Tests

3 tests in Blood, and 646 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 500 ULIDs | 2.38 | 1.04 | 2.3 times faster |
| Write 500 ULIDs | 1.62 | 1 | 1.6 times faster |
| Encode one | 0.00271 | 0.0017 | 1.6 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
