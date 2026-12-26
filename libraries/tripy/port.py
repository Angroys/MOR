"""tripy in Blood: triangles for a polygon."""
import array
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("tripy")
_earclip = _lib.scalar("tripy_earclip", "[f64] mut[u64]")
_total = _lib.scalar("tripy_total_area", "[f64]", "f64")
_NUMBERS = {int, float}
_LARGE = 2 ** 25  # up to here, whole numbers give the same results as floats


def _flat(points):
    kinds = set(map(type, chain.from_iterable(points)))
    if not kinds <= _NUMBERS:
        raise mor_ffi.Unsupported("only int and float are covered")
    flat = array.array("d", chain.from_iterable(points))
    if flat:
        largest = max(max(flat), -min(flat))
        if any(x != x for x in flat) or largest == float("inf") or int in kinds and largest > _LARGE:
            raise mor_ffi.Unsupported("NaN, infinity and very large whole numbers are not covered")
    return flat


def earclip(polygon):
    points = [tuple(p) for p in polygon]
    if set(map(len, points)) - {2}:
        raise TypeError("each point needs two numbers")
    if not points:
        return []
    flat = _flat(points)
    out = array.array("Q", bytes(24 * len(points)))
    n = _earclip(*mor_ffi.view(flat), *mor_ffi.view(out))
    corners = [points[i] for i in out[:n]]
    return list(zip(corners[0::3], corners[1::3], corners[2::3]))


def calculate_total_area(triangles):
    if not triangles:
        return 0
    if set(map(len, triangles)) != {3}:
        raise mor_ffi.Unsupported("each triangle needs three points")
    points = list(chain.from_iterable(triangles))
    if set(map(len, points)) != {2}:
        raise mor_ffi.Unsupported("each point needs two numbers")
    flat = _flat(points)  # keeps the numbers alive during the call
    return _total(*mor_ffi.view(flat))
