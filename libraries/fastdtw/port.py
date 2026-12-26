"""fastdtw in Blood: `fastdtw` and `dtw`."""
import ctypes
import numbers

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("fastdtw")
_run = _lib.scalar("fastdtw_run", "[f64] [f64] u64 i64 u32 f64 mut[f64] mut[u32]")


def _norm(dist, ndim):
    if dist is None:
        return 0, 1.0
    if not isinstance(dist, numbers.Number):
        raise mor_ffi.Unsupported("a distance function written in Python is not covered")
    if dist <= 0:
        raise ValueError("dist cannot be a negative integer")
    if dist != dist:
        raise mor_ffi.Unsupported("dist is NaN")
    return {1: 0, 2: 1, float("inf"): 2}.get(dist, 3), float(dist)


def _search(x, y, radius, dist):
    x = np.ascontiguousarray(np.asanyarray(x, dtype="float"))
    y = np.ascontiguousarray(np.asanyarray(y, dtype="float"))
    if x.ndim != y.ndim or x.ndim not in (1, 2):
        raise mor_ffi.Unsupported("x and y must both have one or two dimensions")
    if x.ndim == 2 and x.shape[1] != y.shape[1]:
        raise ValueError("second dimension of x and y must be the same")
    kind, p = _norm(dist, x.ndim)
    dim = 1 if x.ndim == 1 else x.shape[1]
    if dim == 0:
        raise mor_ffi.Unsupported("points without coordinates")
    cost = ctypes.c_double()
    steps = 2 * (len(x) + len(y))
    path = np.empty(max(steps, 1), dtype=np.uint32)
    n = _run(*mor_ffi.view(x), *mor_ffi.view(y), dim, radius, kind, p, ctypes.byref(cost), 1, *mor_ffi.view(path))
    if n < 0:
        raise ValueError("no path connects the two series")
    flat = path[:2 * n].tolist()
    return cost.value, list(zip(flat[::2], flat[1::2]))


def fastdtw(x, y, radius=1, dist=None):
    if radius < 0 or int(radius) != radius:
        raise mor_ffi.Unsupported("radius must be a whole number from 0")
    return _search(x, y, int(radius), dist)


def dtw(x, y, dist=None):
    return _search(x, y, -1, dist)
