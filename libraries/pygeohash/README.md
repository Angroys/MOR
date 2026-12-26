# pygeohash in Blood

Short text codes for places (geohash). A port of the Python library [pygeohash](https://github.com/wdm0006/pygeohash) 3.6.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/geo.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`encode`, `encode_strictly`, `encode_many`, `decode`, `decode_exactly`, `decode_many`, `get_adjacent` and `get_neighbors`

**Limits:** No bounding boxes, distances, statistics or plots. The original encodes and decodes in C, and only its neighbour functions are Python.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pygeohash
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pygeohash")
```

## Tests

4 tests in Blood, and 1339 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode 1,000 places, one call each | 0.499 | 1.49 | 3.0 times slower |
| Encode 1,000 places in one call | 0.257 | 0.301 | 1.2 times slower |
| Decode 1,000 geohashes | 0.488 | 1.93 | 4.0 times slower |
| Neighbours of 1,000 geohashes | 10.8 | 5.27 | 2.1 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

The original pygeohash already uses compiled code, and that is what the port was compared with.

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
