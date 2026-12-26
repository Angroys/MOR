"""pymannkendall in Blood: `original_test`, `hamed_rao_modification_test` and `sens_slope`."""
import ctypes
from collections import namedtuple

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("pymannkendall")
_run = _lib.scalar("mktest_run", "[f64] f64 u64 u32 mut[f64]")
_slope = _lib.scalar("mktest_slope", "[f64] mut[f64]")
_FIELDS = ["trend", "h", "p", "z", "Tau", "s", "var_s", "slope", "intercept"]
_Test = namedtuple("Mann_Kendall_Test", _FIELDS)
_Modified = namedtuple("Modified_Mann_Kendall_Test_Hamed_Rao_Approach", _FIELDS)
_Slope = namedtuple("Sens_Slope_Test", ["slope", "intercept"])


def _values(x):
    x = np.asarray(x).astype(float)
    if x.ndim == 2 and x.shape[1] == 1:
        x = x.flatten()
    if x.ndim != 1:
        raise mor_ffi.Unsupported("only one series at a time")
    if np.isinf(x).any():
        raise mor_ffi.Unsupported("infinity in the data")
    return np.ascontiguousarray(x)


def _test(kind, x_old, alpha, lags, modified):
    x = _values(x_old)
    out = (ctypes.c_double * 8)()
    if _run(*mor_ffi.view(x), alpha, lags, modified, out, 8) < 0:
        raise ZeroDivisionError("not enough values for this test")
    h, p, z, *rest = out
    trend = "no trend" if not h or z == 0 else "increasing" if z > 0 else "decreasing"
    return kind(trend, bool(h), p, z, *rest)


def original_test(x_old, alpha=0.05):
    return _test(_Test, x_old, alpha, 0, 0)


def hamed_rao_modification_test(x_old, alpha=0.05, lag=None):
    if lag is not None and lag < 0:
        raise mor_ffi.Unsupported("a negative lag")
    return _test(_Modified, x_old, alpha, 0 if lag is None else lag + 1, 1)


def sens_slope(x):
    x = _values(x)
    out = (ctypes.c_double * 2)()
    _slope(*mor_ffi.view(x), out, 2)
    return _Slope(*out)
