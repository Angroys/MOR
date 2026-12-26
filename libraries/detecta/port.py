"""detecta in Blood: `detect_peaks`, `detect_onset`, `detect_seq` and `detect_cusum`, without the plots."""
import math
import numbers

import numpy as np

import mor_ffi

_lib = mor_ffi.Library("detecta")
_peaks = _lib.scalar("detecta_peaks", "[f64] f64 f64 f64 i64 bool bool mut[i64]")
_onset = _lib.scalar("detecta_onset", "[f64] f64 f64 f64 bool f64 f64 mut[i64]")
_seq = _lib.scalar("detecta_seq", "[f64] f64 f64 mut[u8] mut[i64]")
_cusum = _lib.scalar("detecta_cusum", "[f64] f64 f64 i64 f64 f64 u64 bool mut[i64] mut[i64] mut[i64] mut[f64]")
REFERENCES = ("previous", "residual", "run_mean", "mean")


def _signal(x, show):
    if show:
        raise mor_ffi.Unsupported("plots are not covered, pass show=False")
    x = np.ascontiguousarray(np.atleast_1d(x).astype("float64"))
    if x.ndim != 1:
        raise mor_ffi.Unsupported("only signals with one dimension are covered")
    return x


def detect_peaks(x, mph=None, mpd=1, threshold=0, edge="rising", kpsh=False, valley=False, show=False, ax=None, title=True):
    x = _signal(x, show)
    edges = 0
    if edge:
        name = edge.lower()
        edges = {"rising": 1, "falling": 2, "both": 3}.get(name, 4)
    low = -math.inf if mph is None else float(-mph if valley else mph)
    out = np.empty(x.size, dtype=np.int64)
    n = _peaks(*mor_ffi.view(x), low, mpd, threshold, edges, bool(kpsh), bool(valley), *mor_ffi.view(out))
    if n < 0:
        raise mor_ffi.Unsupported("two peaks of the same height are closer than mpd")
    return out[:n].copy()


def detect_onset(x, threshold=0, n_above=1, n_below=0, threshold2=None, n_above2=1, show=False, ax=None):
    x = _signal(x, show)
    out = np.empty(x.size + 1, dtype=np.int64)
    n = _onset(*mor_ffi.view(x), threshold, n_above, n_below, threshold2 is not None, threshold2 or 0.0, n_above2,
               *mor_ffi.view(out))
    return out[:n].reshape(-1, 2).copy() if n else np.array([])


def detect_seq(x, value=np.nan, index=False, min_seq=1, max_alert=0, show=False, ax=None):
    if max_alert:
        raise mor_ffi.Unsupported("messages are not covered")
    kind = np.asarray(x).dtype
    if kind != np.float64 and (kind.kind not in "iub" or np.abs(np.asarray(x, dtype="float64")).max(initial=0) >= 2 ** 53):
        raise mor_ffi.Unsupported("only 64-bit floats and whole numbers below 2**53 are covered")
    if not index:
        len(x)  # one number is an error here
    x = _signal(x, show)
    if index:
        out = np.empty(x.size + 1, dtype=np.int64)
        n = _seq(*mor_ffi.view(x), value, min_seq, None, 0, *mor_ffi.view(out))
        return out[:n].reshape(-1, 2).copy()
    marks = np.zeros(x.size, dtype=bool)
    if x.size:
        _seq(*mor_ffi.view(x), value, min_seq, *mor_ffi.view(marks), None, 0)
    return marks


def detect_cusum(x, threshold=1, drift=0, ending=False, show=True, ax=None, reference="previous", alpha=0.05, n_baseline=None):
    x = _signal(x, show)
    level = 0.0
    if isinstance(reference, numbers.Number) and not isinstance(reference, bool):
        mode, level = 4, float(reference)
    elif reference in REFERENCES:
        mode = REFERENCES.index(reference)
    else:
        raise ValueError(f"reference must be one of {REFERENCES} or a number.")
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in the interval (0, 1].")
    if n_baseline is None:
        n_baseline = max(int(round(0.1 * x.size)), 5)
    elif n_baseline < 1:
        raise ValueError("n_baseline must be a positive integer.")
    at, start, end = np.empty((3, x.size), dtype=np.int64)
    size = np.empty(x.size)
    n = _cusum(*mor_ffi.view(x), threshold, drift, mode, level, alpha, int(n_baseline), bool(ending), *mor_ffi.view(at),
               *mor_ffi.view(start), *mor_ffi.view(end), *mor_ffi.view(size))
    m = n if ending else 0
    return at[:n].copy(), start[:n].copy(), end[:m].copy(), size[:m].copy()
