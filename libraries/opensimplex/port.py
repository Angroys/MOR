"""opensimplex in Blood: the class `OpenSimplex` and the functions of the module, in 2, 3 and 4 dimensions."""
import ctypes
import math
import time

import numpy as np

import mor_ffi

_lib = mor_ffi.Library("opensimplex")
_seed = _lib.function("opensimplex_seed", "i64 mut[u8]", None)
_noise2 = _lib.scalar("opensimplex_noise2", "[u8] f64 f64", "f64")
_noise3 = _lib.scalar("opensimplex_noise3", "[u8] f64 f64 f64", "f64")
_noise4 = _lib.scalar("opensimplex_noise4", "[u8] f64 f64 f64 f64", "f64")
_grid = _lib.function("opensimplex_grid", "[u8] [f64] [f64] [f64] [f64] mut[f64]", None)
_LIMIT = 1e15
DEFAULT_SEED = 3


def _refuse(*values):
    if not all(map(math.isfinite, values)):
        raise ValueError("a coordinate is not a finite number")
    raise mor_ffi.Unsupported("coordinates must be below 1e15")


class OpenSimplex:
    def __init__(self, seed):
        perm = ctypes.create_string_buffer(256)
        _seed(ctypes.c_int64(seed).value, perm, 256)
        self._perm = perm.raw
        self._seed = seed

    def get_seed(self):
        return self._seed

    def noise2(self, x, y):
        if not (-_LIMIT < x < _LIMIT and -_LIMIT < y < _LIMIT):
            _refuse(x, y)
        return _noise2(self._perm, 256, x, y)

    def noise3(self, x, y, z):
        if not (-_LIMIT < x < _LIMIT and -_LIMIT < y < _LIMIT and -_LIMIT < z < _LIMIT):
            _refuse(x, y, z)
        return _noise3(self._perm, 256, x, y, z)

    def noise4(self, x, y, z, w):
        if not (-_LIMIT < x < _LIMIT and -_LIMIT < y < _LIMIT and -_LIMIT < z < _LIMIT and -_LIMIT < w < _LIMIT):
            _refuse(x, y, z, w)
        return _noise4(self._perm, 256, x, y, z, w)

    def _array(self, *axes):
        for a in axes:
            if not isinstance(a, np.ndarray):
                raise TypeError("the coordinates must be NumPy arrays")
            if a.ndim != 1 or a.dtype != np.float64:
                raise mor_ffi.Unsupported("the arrays must have one dimension and 64-bit floats")
            if a.size and not np.abs(a).max() < _LIMIT:
                _refuse(*a.tolist())
        axes = [np.ascontiguousarray(a) for a in axes]
        out = np.empty([a.size for a in reversed(axes)])
        if out.size:
            views = [v for a in axes for v in mor_ffi.view(a)] + [None, 0] * (4 - len(axes))
            _grid(self._perm, 256, *views, *mor_ffi.view(out))
            _lib.check()
        return out

    def noise2array(self, x, y):
        return self._array(x, y)

    def noise3array(self, x, y, z):
        return self._array(x, y, z)

    def noise4array(self, x, y, z, w):
        return self._array(x, y, z, w)


_default = OpenSimplex(DEFAULT_SEED)


def seed(seed=DEFAULT_SEED):
    global _default
    _default = OpenSimplex(seed)


def random_seed():
    seed(time.time_ns())


def get_seed():
    return _default.get_seed()


def noise2(x, y):
    return _default.noise2(x, y)


def noise3(x, y, z):
    return _default.noise3(x, y, z)


def noise4(x, y, z, w):
    return _default.noise4(x, y, z, w)


def noise2array(x, y):
    return _default.noise2array(x, y)


def noise3array(x, y, z):
    return _default.noise3array(x, y, z)


def noise4array(x, y, z, w):
    return _default.noise4array(x, y, z, w)
