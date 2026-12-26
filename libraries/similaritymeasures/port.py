"""similaritymeasures in Blood: Frechet distance, DTW, area, curve length and partial curve mapping."""
import ctypes

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("similaritymeasures")
_frechet = _lib.scalar("simmeas_frechet", "[f64] [f64] u64 u32 f64", "f64")
_dtw = _lib.scalar("simmeas_dtw", "[f64] [f64] u64 u32 f64 mut[f64]")
_path = _lib.scalar("simmeas_path", "[f64] u64 u64 mut[i64]")
_area = _lib.scalar("simmeas_area", "[f64] [f64] mut[f64]")
_length = _lib.scalar("simmeas_curve_length", "[f64] [f64]", "f64")
_pcm = _lib.scalar("simmeas_pcm", "[f64] [f64] u32", "f64")
_view = mor_ffi.view
_METRICS = {"cityblock": 0, "euclidean": 1, "chebyshev": 2, "sqeuclidean": 3}


def _points(exp_data, num_data):
    a = np.ascontiguousarray(exp_data, dtype=np.float64)
    b = np.ascontiguousarray(num_data, dtype=np.float64)
    if a.ndim != 2 or b.ndim != 2 or a.shape[1] != b.shape[1]:
        raise ValueError("both curves must be 2-D arrays with the same number of columns")
    if not a.size or not b.size:
        raise ValueError("a curve has no points")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise mor_ffi.Unsupported("NaN or infinity in a curve")
    return a, b


def _curves(exp_data, num_data):
    for d in (exp_data, num_data):
        if not isinstance(d, np.ndarray):
            raise TypeError("the curves must be NumPy arrays")
        if d.dtype != np.float64 or d.ndim != 2 or d.shape[1] != 2:
            raise mor_ffi.Unsupported("the curves must be float64 arrays with two columns")
    return _points(exp_data, num_data)


def frechet_dist(exp_data, num_data, p=2):
    a, b = _points(exp_data, num_data)
    kind = {1: 0, 2: 1, float("inf"): 2}.get(p, 4)
    return _frechet(*_view(a), *_view(b), a.shape[1], kind, float(p))


def dtw(exp_data, num_data, metric="euclidean", **kwargs):
    if metric not in _METRICS or kwargs:
        raise mor_ffi.Unsupported(f"metric {metric!r} with {kwargs}")
    a, b = _points(exp_data, num_data)
    d = np.empty((len(a), len(b)))
    _dtw(*_view(a), *_view(b), a.shape[1], _METRICS[metric], 2.0, *_view(d))
    return float(d[-1, -1]), d


def dtw_path(d):
    n, m = d.shape
    if not d.size:
        raise ValueError("the matrix is empty")
    d = np.ascontiguousarray(d, dtype=np.float64)
    path = np.empty(2 * (n + m), dtype=np.int64)
    k = _path(*_view(d), n, m, *_view(path))
    return path[:2 * k].reshape(k, 2)[::-1]


def area_between_two_curves(exp_data, num_data):
    a, b = _curves(exp_data, num_data)
    out = ctypes.c_double()
    if _area(*_view(a), *_view(b), ctypes.byref(out), 1) < 0:
        raise ValueError("a curve with one point has no segment to split")
    return out.value


def curve_length_measure(exp_data, num_data):
    a, b = _curves(exp_data, num_data)
    return _length(*_view(a), *_view(b))


def pcm(exp_data, num_data, norm_seg_length=False):
    a, b = _curves(exp_data, num_data)
    return _pcm(*_view(a), *_view(b), bool(norm_seg_length))
