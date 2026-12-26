# pynmea2 in Blood

Reading GPS receivers (NMEA 0183). A port of the Python library [pynmea2](https://github.com/Knio/pynmea2) 1.19.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse` with checksums for GGA, RMC, GLL, GSA, GSV, VTG, ZDA, HDT, HDG, DBT, DPT and MWV, their fields, `latitude`, `longitude`, `is_valid`, `datetime` of RMC and `render`, and query sentences

**Limits:** The other 46 sentence types and those of manufacturers are refused. No stream reader and no file reader, no `repr` with all fields, and no `datetime` for ZDA. Blood reads the sentence and the position. The other fields are read in Python, as in the original.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build pynmea2
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("pynmea2")
```

## Tests

5 tests in Blood, and 563 cases with the same result as the original. The port refused 3 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Positions from 300 lines | 3.67 | 1.62 | 2.3 times faster |
| Parse 300 mixed lines | 1.52 | 0.891 | 1.7 times faster |
| Write one sentence | 0.00348 | 0.00145 | 2.4 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
