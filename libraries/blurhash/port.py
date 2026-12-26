"""blurhash in Blood: `blurhash_encode`, `blurhash_decode` and `blurhash_components`."""
import array
import math
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("blurhash")
_encode = _lib.function("blurhash_encode", "[f64] u64 u64 u64 u64 bool mut[u8]")
_srgb = _lib.function("blurhash_decode_srgb", "[u8] u64 u64 f64 mut[u8]")
_linear = _lib.function("blurhash_decode_linear", "[u8] u64 u64 f64 mut[f64]")
_size = _lib.scalar("blurhash_size", "[u8]")


def _text(blurhash):
    return blurhash.encode("utf-8", "replace")


def blurhash_components(blurhash):
    data = _text(blurhash)
    n = _size(data, len(data))
    if n < 0:
        mor_ffi.refuse("blurhash_components", n)
    return n % 256, n // 256


def _flat(image):
    """(values, width, height), with three values per pixel."""
    height, width = len(image), len(image[0])
    if hasattr(image, "astype"):  # NumPy
        values = array.array("d")
        values.frombytes(image[:, :, :3].astype("float64").tobytes())
        if image.shape[2] < 3:
            raise IndexError("a pixel needs three values")
        return values, width, height
    if any(len(row) != width for row in image) or set(map(len, chain.from_iterable(image))) != {3}:
        image = [[(row[x][0], row[x][1], row[x][2]) for x in range(width)] for row in image]
    return array.array("d", chain.from_iterable(chain.from_iterable(image))), width, height


def blurhash_encode(image, components_x=4, components_y=4, linear=False):
    if components_x < 1 or components_x > 9 or components_y < 1 or components_y > 9:
        raise ValueError("x and y component counts must be between 1 and 9 inclusive.")
    values, width, height = _flat(image)
    if not width:
        raise ValueError("the image is empty")
    out = bytearray(6 + 2 * 81)
    buffer = (mor_ffi.ctypes.c_char * len(out)).from_buffer(out)
    n = _encode(*mor_ffi.view(values), width, height, components_x, components_y, bool(linear), buffer, len(out))
    if n <= 0:
        _lib.check()
        mor_ffi.refuse("blurhash_encode", n)
    return out[:n].decode("ascii")


def blurhash_decode(blurhash, width, height, punch=1.0, linear=False):
    if not math.isfinite(punch):
        raise mor_ffi.Unsupported("punch must be a finite number")
    data = _text(blurhash)
    w, h = max(width, 0), max(height, 0)
    size = w * h * 3
    out = array.array("d", bytes(size * 8)) if linear else array.array("B", bytes(size))
    n = (_linear if linear else _srgb)(data, len(data), w, h, punch, *mor_ffi.view(out))
    if n <= 0:
        _lib.check()
        mor_ffi.refuse("blurhash_decode", n)
    v = out.tolist()
    pixels = [v[i:i + 3] for i in range(0, size, 3)]
    return [pixels[y * w:(y + 1) * w] for y in range(h)]
