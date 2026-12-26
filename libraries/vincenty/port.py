"""vincenty in Blood: distance between two places on the WGS 84 ellipsoid."""
import array
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("vincenty")
_inverse = _lib.scalar("vincenty_inverse", "f64 f64 f64 f64", "f64")
_many = _lib.scalar("vincenty_many", "[f64] [f64] mut[f64]")
_ERROR = float("-inf")


def _finish(s, miles):
    if s != s:
        return None
    if s == _ERROR:
        raise ValueError("math domain error")
    return round(s * 0.621371 if miles else s, 6)


def vincenty_inverse(point1, point2, miles=False):
    return _finish(_inverse(point1[0], point1[1], point2[0], point2[1]), miles)


vincenty = vincenty_inverse


def vincenty_many(points1, points2, miles=False):
    """Not in the original: one call for two lists of the same length, with (latitude, longitude) pairs."""
    a, b = (array.array("d", chain.from_iterable(p)) for p in (points1, points2))
    if len(a) != len(b) or len(a) != 2 * len(points1):
        raise ValueError("both lists need the same number of pairs")
    out = array.array("d", bytes(4 * len(a)))
    if out:
        _many(*mor_ffi.view(a), *mor_ffi.view(b), *mor_ffi.view(out))
    return [_finish(s, miles) for s in out]
