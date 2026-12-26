# srt in Blood

SRT subtitles: read, sort and write. A port of the Python library [srt](https://github.com/cdown/srt) 3.5.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`parse` with `ignore_errors`, `compose` with all options, `sort_and_reindex`, `make_legal_content`, `Subtitle.to_srt`, `srt_timestamp_to_timedelta` and `timedelta_to_srt_timestamp`

**Limits:** `parse` reads the whole text before it returns the first subtitle, and writes no log messages. A number with more than 12 digits, a NUL in a subtitle that is written, and subtitles with and without an index at the same time are refused. None of the command line tools.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build srt
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("srt")
```

## Tests

5 tests in Blood, and 3147 cases with the same result as the original. The port refused 2 more cases, because it does not cover them.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Read 1,000 subtitles | 9.18 | 1.7 | 5.4 times faster |
| Write 1,000 subtitles | 5.41 | 1.17 | 4.6 times faster |
| Read one time | 0.00245 | 0.00142 | 1.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
