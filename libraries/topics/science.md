# Science and signals: 14 Python libraries in Blood

Ports for time series, rotations, statistics and biology. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [ahrs-blood](../../../../../ahrs-blood) | Orientation from motion sensors | 10 seconds with three sensors, 1,000 samples | 134 | 0.26 | 4.1 to 514 times faster |
| [chemparse-blood](../../../../../chemparse-blood) | Chemical formulas as amounts per element | Parse 300 simple formulas | 7.13 | 1.37 | 5.2 to 132 times faster |
| [detecta-blood](../../../../../detecta-blood) | Peaks, onsets, repeated values and abrupt changes in a signal | Peaks of 5,000 samples, 20 apart | 1.43 | 0.105 | 1.9 to 240 times faster |
| [fastdtw-blood](../../../../../fastdtw-blood) | Aligning two time series of different speed | Align two series of 1,000 values | 69 | 0.35 | 3.6 to 335 times faster |
| [lttb-blood](../../../../../lttb-blood) | Thinning out time series for charts without losing the peaks | Thin 100,000 points to 1,000 | 30.6 | 0.545 | 8.3 to 56 times faster |
| [nolds-blood](../../../../../nolds-blood) | Entropy, fractal dimension and memory of time series | Sample entropy of 1,000 values | 77.3 | 1.42 | 15 to 1,092 times faster |
| [pymannkendall-blood](../../../../../pymannkendall-blood) | Testing whether a time series goes up or down | Trend test for 365 values | 8.57 | 0.614 | 2.9 to 46 times faster |
| [pynmea2-blood](../../../../../pynmea2-blood) | Reading GPS receivers (NMEA 0183) | Positions from 300 lines | 3.67 | 1.62 | 1.7 to 2.4 times faster |
| [pyquaternion-blood](../../../../../pyquaternion-blood) | Rotations in space with quaternions | Rotate 300 vectors one by one | 9.71 | 0.835 | 2.2 to 12 times faster |
| [pyteomics-blood](../../../../../pyteomics-blood) | Peptide masses and protein digestion | Digest 20 new proteins with trypsin | 1.96 | 0.83 | from 40 times slower to 2.4 times faster |
| [runstats-blood](../../../../../runstats-blood) | Mean, variance, skewness and regression of a stream of numbers | Statistics of a list of 10,000 numbers | 9.17 | 0.489 | 1.3 to 19 times faster |
| [similaritymeasures-blood](../../../../../similaritymeasures-blood) | Measuring how alike two curves are | Frechet distance of two curves with 200 points | 36.4 | 0.317 | 2.3 to 479 times faster |
| [swalign-blood](../../../../../swalign-blood) | Alignment of DNA and protein sequences | Find a read of 158 letters in 300 | 60.5 | 0.54 | from about the same to 112 times faster |
| [transforms3d-blood](../../../../../transforms3d-blood) | Converting rotations between angles, matrices and quaternions | 300 angles to matrices, one by one | 1.26 | 1.16 | from about the same to 3.1 times faster |

"Compiled" means that the original already uses compiled code.
