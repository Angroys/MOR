"""nolds in Blood: `sampen`, `corr_dim`, `hurst_rs` and `dfa`."""
import ctypes
import math
import warnings

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("nolds")
_deviation = _lib.scalar("nolds_deviation", "[f64]", "f64")
_sampen = _lib.scalar("nolds_sampen", "[f64] u64 u64 f64 u32 u32 mut[u64]")
_corr_dim = _lib.scalar("nolds_corr_dim", "[f64] u64 u64 [f64] u32 mut[f64]")
_hurst = _lib.scalar("nolds_hurst", "[f64] [i64] u32 u64 mut[f64]")
_dfa = _lib.scalar("nolds_dfa", "[f64] [i64] u32 mut[f64]")
_view = mor_ffi.view


def rowwise_chebyshev(x, y):
    return np.max(np.abs(x - y), axis=1)


def rowwise_euclidean(x, y):
    return np.sqrt(np.sum((x - y) ** 2, axis=1))


def _data(data):
    data = np.asarray(data)
    if data.ndim != 1 or data.dtype.kind not in "fiub":
        raise mor_ffi.Unsupported("only one-dimensional lists of numbers are covered")
    data = np.ascontiguousarray(data, dtype=np.float64)
    if not np.isfinite(data).all():
        raise mor_ffi.Unsupported("NaN or infinity in the data")
    return data


def _plain_options(fit, *debug):
    if fit != "poly":
        raise mor_ffi.Unsupported("only fit='poly' is covered, because RANSAC is random")
    if any(debug):
        raise mor_ffi.Unsupported("debug output is not covered")


def _distance(dist):
    known = {"rowwise_chebyshev": 0, "rowwise_euclidean": 1}
    if getattr(dist, "__name__", None) not in known:
        raise mor_ffi.Unsupported("only rowwise_chebyshev and rowwise_euclidean are covered")
    return known[dist.__name__]


def _embeds(data, emb_dim, lag):
    if emb_dim < 1 or lag < 1 or emb_dim != int(emb_dim) or lag != int(lag):
        raise mor_ffi.Unsupported("emb_dim and lag must be whole numbers from 1")
    need = (emb_dim - 1) * lag + 1
    if len(data) < need:
        raise ValueError(f"cannot embed data of length {len(data)}, minimum required length is {need}")


def _finish(name, n, out):
    if n < 0:
        raise mor_ffi.Unsupported(f"{name}: a line needs at least two different points")
    return out.value


def sampen(data, emb_dim=2, tolerance=None, lag=1, dist=rowwise_chebyshev, closed=False, debug_plot=False,
           debug_data=False, plot_file=None):
    _plain_options("poly", debug_plot, debug_data)
    data = _data(data)
    _embeds(data, emb_dim + 1, lag)
    if tolerance is None:
        tolerance = _deviation(*_view(data)) * 0.1164 * (0.5627 * np.log(emb_dim) + 1.3334)
    counts = (ctypes.c_uint64 * 2)()
    _sampen(*_view(data), emb_dim, lag, tolerance, bool(closed), _distance(dist), counts, 2)
    short, long = counts
    if short and long:
        return -math.log(1.0 * long / short)
    warnings.warn("Zero vectors are within tolerance. Consider raising the tolerance parameter.", RuntimeWarning)
    return math.nan if not short and not long else -math.inf if not short else math.inf


def corr_dim(data, emb_dim, lag=1, rvals=None, dist=rowwise_euclidean, fit="RANSAC", debug_plot=False,
             debug_data=False, plot_file=None):
    _plain_options(fit, debug_plot, debug_data)
    data = _data(data)
    if rvals is None:
        sd = _deviation(*_view(data))
        low, high = 0.1 * sd, 0.5 * sd
        assert high > low
        steps = int(np.floor(np.log(1.0 * high / low) / np.log(1.03)))
        rvals = [low * 1.03 ** i for i in range(steps + 1)]
    _embeds(data, emb_dim, lag)
    if len(data) - (emb_dim - 1) * lag < 2:
        raise ZeroDivisionError("float division by zero")
    rvals = np.array(rvals, dtype=np.float64)
    if not (rvals > 0).all():
        raise mor_ffi.Unsupported("all rvals must be greater than 0")
    out = ctypes.c_double()
    return _finish("corr_dim", _corr_dim(*_view(data), emb_dim, lag, *_view(rvals), 1 - _distance(dist),
                                         ctypes.byref(out), 1), out)


def _sizes(nvals, least, data):
    a = np.array(nvals)
    if a.dtype.kind not in "iu" or a.ndim != 1 or (a < least).any():
        raise mor_ffi.Unsupported(f"nvals must be whole numbers from {least}")
    return a.astype(np.int64)


def hurst_rs(data, nvals=None, fit="RANSAC", debug_plot=False, debug_data=False, plot_file=None, corrected=True,
             unbiased=True):
    _plain_options(fit, debug_plot, debug_data)
    data = _data(data)
    if nvals is None:
        if len(data) < 2:
            raise mor_ffi.Unsupported("fewer than two values")
        l = np.log(len(data))
        middle = l * 0.375 + 1.0 * np.arange(15) / 15 * (l * 0.25)
        nvals = np.unique(np.round(np.exp(middle)).astype("int32"))
    nvals = _sizes(nvals, 2, data)
    out = ctypes.c_double()
    return _finish("hurst_rs", _hurst(*_view(data), *_view(nvals), bool(corrected), 1 if unbiased else 0,
                                      ctypes.byref(out), 1), out)


def dfa(data, nvals=None, overlap=True, order=1, fit_trend="poly", fit_exp="RANSAC", debug_plot=False,
        debug_data=False, plot_file=None):
    _plain_options(fit_trend, debug_plot, debug_data)
    _plain_options(fit_exp)
    if order != 1:
        raise mor_ffi.Unsupported("only straight trends (order=1) are covered")
    data = _data(data)
    n = len(data)
    if nvals is None:
        if n > 70:
            top, nvals = 0.1 * n, [4]
            for i in range(int(np.floor(np.log(1.0 * top / 4) / np.log(1.2))) + 1):
                size = int(np.floor(4 * 1.2 ** i))
                if size > nvals[-1]:
                    nvals.append(size)
        else:
            nvals = [4, 5, 6, 7, 8, 9] if n > 10 else [n - 2, n - 1]
    if len(nvals) < 2:
        raise ValueError("at least two nvals are needed")
    if min(nvals) < 2:
        raise ValueError("nvals must be at least two")
    if max(nvals) >= n:
        raise ValueError("nvals cannot be larger than the input size")
    nvals = _sizes(nvals, 3, data)  # a line through two points leaves only rounding noise
    out = ctypes.c_double()
    return _finish("dfa", _dfa(*_view(data), *_view(nvals), bool(overlap), ctypes.byref(out), 1), out)
