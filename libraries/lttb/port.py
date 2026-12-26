"""lttb in Blood: `downsample`."""
import mor_ffi
import numpy as np

_run = mor_ffi.Library("lttb").scalar("lttb_downsample", "[f64] mut[f64]")
_EMPTY = np.empty(0)
default_validators = object()


def downsample(data, n_out, validators=default_validators):
    if validators is not default_validators:
        raise mor_ffi.Unsupported("only the default checks are covered")
    if not isinstance(data, np.ndarray):
        raise TypeError("data must be a NumPy array")
    if data.ndim != 2 or data.shape[1] != 2:
        raise ValueError("data is not a 2D array with 2 columns")
    if data.dtype.kind not in "fiu":
        raise mor_ffi.Unsupported(f"values of type {data.dtype}")
    if n_out > len(data):
        raise ValueError("n_out must be <= number of rows in data")
    flat = np.ascontiguousarray(data, dtype=np.float64)
    if n_out != len(data) and n_out < 3:
        raise ValueError("Can only downsample to a minimum of 3 points")
    out = _EMPTY if n_out == len(data) else np.empty((n_out, 2))
    if _run(*mor_ffi.view(flat), *mor_ffi.view(out)) < 0:
        raise ValueError("data contains NaN values or the first column is not strictly increasing")
    return data if n_out == len(data) else out
