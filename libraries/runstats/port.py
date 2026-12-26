"""runstats in Blood: `Statistics` and `Regression`."""
import ctypes

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("runstats")
_push = _lib.function("runstats_push", "mut[f64] f64", None)
_push_all = _lib.function("runstats_push_all", "mut[f64] [f64]", None)
_merge = _lib.scalar("runstats_merge", "mut[f64] [f64]")
_result = _lib.scalar("runstats_result", "[f64] u32 f64 mut[f64]")
_push_pair = _lib.function("runstats_push_pair", "mut[f64] f64 f64", None)
_push_pairs = _lib.function("runstats_push_pairs", "mut[f64] [f64]", None)
_merge_pairs = _lib.scalar("runstats_merge_pairs", "mut[f64] [f64]")
_regression = _lib.scalar("runstats_regression", "[f64] u32 f64 mut[f64]")
_One = ctypes.c_double * 7
_Two = ctypes.c_double * 16
_NAN = float("nan")


def _number(call, state, size, which, ddof):
    out = ctypes.c_double()
    if call(state, size, which, ddof, ctypes.byref(out), 1) < 0:
        raise ZeroDivisionError("float division by zero")
    if out.value != out.value and which == 1 and size == 7 and all(v == v for v in state):
        raise mor_ffi.Unsupported("the original gives a complex number here")
    return out.value


def _floats(iterable, shape):
    a = np.array(iterable if isinstance(iterable, (list, tuple, np.ndarray)) else list(iterable), dtype=np.float64)
    if a.size and a.ndim != shape:
        raise TypeError("unexpected shape of the values")
    if shape == 2 and a.size and a.shape[1] != 2:
        raise ValueError("each item must be a pair")
    return np.ascontiguousarray(a)


class Statistics:
    __slots__ = ("_s",)

    def __init__(self, iterable=()):
        self._s = _One(0, 0, 0, 0, 0, _NAN, _NAN)
        if not (isinstance(iterable, tuple) and not iterable):
            _push_all(self._s, 7, *mor_ffi.view(_floats(iterable, 1)))

    def clear(self):
        self._s = _One(0, 0, 0, 0, 0, _NAN, _NAN)

    def get_state(self):
        return tuple(self._s)

    def set_state(self, state):
        self._s = _One(*state)

    @classmethod
    def fromstate(cls, state):
        stats = cls()
        stats.set_state(state)
        return stats

    def __eq__(self, that):
        return self.get_state() == that.get_state()

    def __ne__(self, that):
        return self.get_state() != that.get_state()

    __hash__ = None

    def __reduce__(self):
        return Statistics.fromstate, (self.get_state(),)

    def copy(self, _=None):
        return self.fromstate(self._s)

    __copy__ = __deepcopy__ = copy

    def __len__(self):
        return int(self._s[0])

    def push(self, value):
        _push(self._s, 7, value)

    def minimum(self):
        return self._s[5]

    def maximum(self):
        return self._s[6]

    def mean(self):
        return self._s[1]

    def variance(self, ddof=1.0):
        return _number(_result, self._s, 7, 0, ddof)

    def stddev(self, ddof=1.0):
        return _number(_result, self._s, 7, 1, ddof)

    def skewness(self):
        return _number(_result, self._s, 7, 2, 0.0)

    def kurtosis(self):
        return _number(_result, self._s, 7, 3, 0.0)

    def __iadd__(self, that):
        if _merge(self._s, 7, that._s, 7) < 0:
            raise OverflowError("Numerical result out of range")
        return self

    def __add__(self, that):
        return self.copy().__iadd__(that)

    def __imul__(self, that):
        for k in (0, 2, 3, 4):
            self._s[k] *= that
        return self

    def __mul__(self, that):
        return self.copy().__imul__(that)

    __rmul__ = __mul__


class Regression:
    __slots__ = ("_s",)

    def __init__(self, iterable=()):
        self.clear()
        if not (isinstance(iterable, tuple) and not iterable):
            _push_pairs(self._s, 16, *mor_ffi.view(_floats(iterable, 2)))

    def clear(self):
        empty = (0, 0, 0, 0, 0, _NAN, _NAN)
        self._s = _Two(0, 0, *empty, *empty)

    def get_state(self):
        s = tuple(self._s)
        return s[0], s[1], s[2:9], s[9:]

    def set_state(self, state):
        count, sxy, x, y = state
        self._s = _Two(count, sxy, *x, *y)

    fromstate = classmethod(Statistics.fromstate.__func__)
    __eq__ = Statistics.__eq__
    __ne__ = Statistics.__ne__
    __hash__ = None
    __len__ = Statistics.__len__

    def copy(self, _=None):
        return self.fromstate(self.get_state())

    __copy__ = __deepcopy__ = copy

    def __reduce__(self):
        return Regression.fromstate, (self.get_state(),)

    def push(self, xcoord, ycoord):
        _push_pair(self._s, 16, xcoord, ycoord)

    def slope(self, ddof=1.0):
        return _number(_regression, self._s, 16, 0, ddof)

    def intercept(self, ddof=1.0):
        return _number(_regression, self._s, 16, 1, ddof)

    def correlation(self, ddof=1.0):
        return _number(_regression, self._s, 16, 2, ddof)

    def __iadd__(self, that):
        if _merge_pairs(self._s, 16, that._s, 16) < 0:
            raise OverflowError("Numerical result out of range")
        return self

    def __add__(self, that):
        return self.copy().__iadd__(that)
