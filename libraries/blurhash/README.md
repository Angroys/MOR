# blurhash in Blood

Short text placeholders for images. A port of the Python library [blurhash](https://github.com/halcy/blurhash-python) 1.1.5 to [Blood](https://github.com/anomalyco/blood), called from Python.

[Topic page](../topics/graphics.md) · [All libraries](../README.md) · [Port](port.py) · [Tests and benchmarks](suite.py)

## What it covers

`blurhash_encode`, `blurhash_decode` and `blurhash_components`

**Limits:** The base 83 and colour helpers are not offered. Linear output is compared with a tolerance of 1e-14. Part of the gain is a better method: the port computes each cosine once and not once per pixel.

## Use

From the main folder of this repository:

```sh
python3 libraries/run.py build blurhash
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
port = mor_ffi.load("blurhash")
```

## Tests

3 tests in Blood, and 263 cases with the same result as the original.

## Benchmarks

Processor time in milliseconds. Lower is better.

| Task | Python | Blood | Result |
| --- | ---: | ---: | --- |
| Encode a 32 x 32 image, 4 x 4 components | 7.89 | 0.356 | 22 times faster |
| Decode to 32 x 32 pixels | 9.98 | 0.29 | 34 times faster |
| Decode to 1 pixel, 1 component | 0.00441 | 0.00424 | about the same |

Linux x86_64, Python 3.11.2. [How it was measured](../README.md#how-the-ports-were-measured)

## License

The original is under MIT, and its license text is in [LICENSE.original](LICENSE.original). The port keeps that license. This project is not affiliated with the original project.
