"""pygeohash in Blood: encode, decode and the neighbours of a geohash."""
import array
import ctypes
from typing import NamedTuple

import mor_ffi

_lib = mor_ffi.Library("pygeohash")
_encode = _lib.scalar("pygeohash_encode", "f64 f64 mut[u8]")
_encode_many = _lib.scalar("pygeohash_encode_many", "[f64] [f64] u64 mut[u8]")
_decode = _lib.scalar("pygeohash_decode", "[u8] mut[f64]")
_adjacent = _lib.scalar("pygeohash_adjacent", "[u8] u64 mut[u8]")
_neighbors = _lib.scalar("pygeohash_neighbors", "[u8] mut[u8]")
_buffers = [None] + [ctypes.c_char * n for n in range(1, 13)]
_f64x4 = ctypes.c_double * 4
_DIRECTIONS = {"right": 0, "left": 1, "top": 2, "bottom": 3}


class LatLong(NamedTuple):
    latitude: float
    longitude: float


class ExactLatLong(NamedTuple):
    latitude: float
    longitude: float
    latitude_error: float
    longitude_error: float


def _precision(precision):
    if type(precision) is not int or not 1 <= precision <= 12:
        raise ValueError(f"Precision must be an integer between 1 and 12, but got {precision!r}.")


def encode(latitude, longitude, precision=12):
    _precision(precision)
    if latitude is True or latitude is False or longitude is True or longitude is False:
        raise ValueError("Latitude and longitude must be numbers, not bool.")
    out = _buffers[precision]()
    if _encode(latitude, longitude, out, precision) < 0:
        raise ValueError(f"Coordinates out of range: {latitude}, {longitude}")
    return out.raw.decode("ascii")


encode_strictly = encode


def encode_many(latitudes, longitudes, precision=12):
    _precision(precision)
    latitudes, longitudes = list(latitudes), list(longitudes)
    if bool in set(map(type, latitudes)) | set(map(type, longitudes)):
        raise ValueError("Latitude and longitude must be numbers, not bool.")
    if len(latitudes) != len(longitudes):
        raise ValueError("latitudes and longitudes must have the same length")
    if not latitudes:
        return []
    a, b = array.array("d", latitudes), array.array("d", longitudes)
    n = len(a) * precision
    out = (ctypes.c_char * n)()
    code = _encode_many(*mor_ffi.view(a), *mor_ffi.view(b), precision, out, n)
    if code < 0:
        raise ValueError(f"Coordinates out of range (at index {-1 - code})")
    text = out.raw.decode("ascii")
    return [text[i:i + precision] for i in range(0, n, precision)]


def _hash(geohash):
    if not isinstance(geohash, str):
        raise ValueError(f"Geohash must be a string, but got {type(geohash).__name__}.")
    # The original lowers the text first, which turns the Kelvin sign into a plain k.
    return (geohash if geohash.isascii() else geohash.lower()).encode("utf-8")


def decode_exactly(geohash):
    data, out = _hash(geohash), _f64x4()
    if _decode(data, len(data), out, 4) < 0:
        raise ValueError(f"Invalid geohash: {geohash!r}")
    return ExactLatLong(*out)


def decode(geohash):
    data, out = _hash(geohash), _f64x4()
    if _decode(data, len(data), out, 4) < 0:
        raise ValueError(f"Invalid geohash: {geohash!r}")
    return LatLong(out[0], out[1])


def decode_many(geohashes):
    if isinstance(geohashes, str):
        raise TypeError("geohashes must be an iterable of geohash strings, not a single str")
    return [decode(g) for g in geohashes]


def _cell(geohash):
    data = _hash(geohash)
    if not 1 <= len(data) <= 12:
        raise ValueError(f"Invalid geohash: {geohash!r}")
    return data


def get_adjacent(geohash, direction):
    data = _cell(geohash)
    if direction not in _DIRECTIONS:
        raise ValueError(f"Invalid direction: {direction!r}")
    out = _buffers[len(data)]()
    if _adjacent(data, len(data), _DIRECTIONS[direction], out, len(data)) < 0:
        raise ValueError(f"No adjacent geohash to the {direction} of {geohash!r}")
    return out.raw.decode("ascii")


def get_neighbors(geohash, include_self=False):
    data = _cell(geohash)
    n = len(data)
    out = (ctypes.c_char * (9 * n))()
    count = _neighbors(data, n, out, 9 * n)
    if count < 0:
        raise ValueError(f"Invalid geohash: {geohash!r}")
    text = out.raw.decode("ascii")
    cells = {text[i:i + n] for i in range(0, count * n, n)}
    if not include_self:
        cells.discard(text[:n])
    return sorted(cells)
