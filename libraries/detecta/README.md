# detecta in Blood

Peaks, onsets, repeated values and abrupt changes in a signal. A port of the Python library [detecta](https://github.com/demotu/detecta) 0.1.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/science.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`detect_peaks`, `detect_onset`, `detect_seq` and `detect_cusum` with all their detection options

**Limits:** No plots, so `detect_cusum` needs `show=False`, and no `max_alert` messages. `detect_peaks` refuses two peaks of the same height that are closer than `mpd`, because the original then depends on an unstable sort of NumPy. The gain with `mpd` comes partly from looking only at the neighbors of a peak.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build detecta
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("detecta")
```

## Tests

5 tests in Blood, and 1446 cases with the same result as the original. The port refused 28 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Peaks of 5,000 samples, 20 apart | 1.43 | 0.105 | 14 times faster |
| Peaks of 200 samples | 0.0376 | 0.0131 | 2.9 times faster |
| Onsets in 5,000 samples | 0.0592 | 0.0307 | 1.9 times faster |
| Changes in 5,000 samples | 8.34 | 0.0348 | 240 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
