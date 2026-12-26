"""polyline in Blood: encode and decode Google's polyline text."""
import array
import ctypes
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("polyline")
_encode = _lib.scalar("polyline_encode", "[f64] f64 bool mut[u8]")
_decode = _lib.scalar("polyline_decode", "[u8] f64 bool mut[f64]")
_PAIRS = {2}


def _factor(precision):
    if type(precision) is not int or not 0 <= precision <= 15:
        raise mor_ffi.Unsupported("precision must be from 0 to 15")
    return float(10 ** precision)


def decode(expression, precision=5, geojson=False):
    factor = _factor(precision)
    if not expression.isascii():
        raise mor_ffi.Unsupported("only ASCII text is covered")
    data = expression.encode("ascii")
    if not data:
        return []
    out = array.array("d", bytes(8 * len(data) + 8))
    n = _decode(data, len(data), factor, geojson is True, *mor_ffi.view(out))
    if n == -1:
        raise IndexError("string index out of range")
    if n < 0:
        mor_ffi.refuse("polyline_decode", n)
    return list(zip(out[0:n:2], out[1:n:2]))


def encode(coordinates, precision=5, geojson=False):
    factor = _factor(precision)
    if len(coordinates) == 0:
        return ""
    if set(map(len, coordinates)) != _PAIRS:
        if geojson is True:
            raise mor_ffi.Unsupported("with geojson, each point needs two numbers")
        coordinates = [(c[0], c[1]) for c in coordinates]
    flat = array.array("d", chain.from_iterable(coordinates))
    cap = 8 * len(flat) + 16
    while True:
        out = (ctypes.c_char * cap)()
        n = _encode(*mor_ffi.view(flat), factor, geojson is True, out, cap)
        if n < 0:
            mor_ffi.refuse("polyline_encode", n)
        if n <= cap:
            return ctypes.string_at(out, n).decode("ascii")
        cap = n
