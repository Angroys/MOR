# hexdump in Blood

Hex dumps with addresses and text, and back to bytes. A port of the Python library [hexdump](https://pypi.org/project/hexdump/) 3.3 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/formats.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`hexdump` with its three kinds of result, `dumpgen`, `dump` with `size` and `sep`, `restore` for the formats of hexdump, Scapy and Far Manager, and `dehex`

**Limits:** `dumpgen` and printing make the whole dump first, so an endless file does not work. A file that returns less than 16 bytes before its end, a negative `size` and data above 4 GB are refused. No command line tool and no `chunks` helpers.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hexdump
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hexdump")
```

## Tests

4 tests in Blood, and 1334 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Dump 16 KB | 4.99 | 0.0815 | 61 times faster |
| Dump a packet of 60 bytes | 0.0189 | 0.00208 | 9.1 times faster |
| Restore 16 KB from its dump | 1.12 | 0.258 | 4.4 times faster |
| Hex text of 16 KB | 2.25 | 0.112 | 20 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under Public Domain, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
