# hpack in Blood

Compression of HTTP/2 headers. A port of the Python library [hpack](https://github.com/python-hyper/hpack) 4.2.0 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/encoding.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`Encoder`, `Decoder` with their size limits, `HeaderTuple`, `NeverIndexedHeaderTuple`, `decode_huffman`, and `huffman_encode` for the encoder of the Huffman code

**Limits:** After an error a `Decoder` refuses further blocks, because HTTP/2 closes the connection there. The table cannot be read or changed directly, and `Encoder.add` is missing. Tables up to 1 GB.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build hpack
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("hpack")
```

## Tests

4 tests in Blood, and 1511 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode the first request, 10 headers | 0.0795 | 0.0141 | 5.6 times faster |
| Decode it | 0.0898 | 0.0143 | 6.3 times faster |
| Encode the same request again | 0.0205 | 0.0123 | 1.7 times faster |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
