"""colormath in Blood: the four Delta E formulas of `colormath.color_diff_matrix`, on NumPy arrays of Lab colours."""
import numpy as np

import mor_ffi

_lib = mor_ffi.Library("colormath")
_delta = _lib.function("colormath_delta_e", "u32 [f64] [f64] [f64] mut[f64]")


def _run(kind, vector, matrix, *weights):
    if not (isinstance(vector, np.ndarray) and isinstance(matrix, np.ndarray)):
        raise TypeError("the colours must be NumPy arrays")
    if vector.dtype != np.float64 or matrix.dtype != np.float64:
        raise mor_ffi.Unsupported("the arrays must have 64-bit floats")
    if vector.shape != (3,) or matrix.ndim != 2 or matrix.shape[1] != 3:
        raise mor_ffi.Unsupported("one Lab colour and an array of n x 3 are covered")
    vector, matrix = np.ascontiguousarray(vector), np.ascontiguousarray(matrix)
    k = np.array(weights, dtype=np.float64)
    if weights and not k.all():
        raise mor_ffi.Unsupported("a weight of 0 is not covered")
    out = np.empty(len(matrix))
    if len(out):
        _delta(kind, *mor_ffi.view(vector), *mor_ffi.view(matrix), *mor_ffi.view(k), *mor_ffi.view(out)) or _lib.check()
    return out


def delta_e_cie1976(lab_color_vector, lab_color_matrix):
    return _run(0, lab_color_vector, lab_color_matrix)


def delta_e_cie1994(lab_color_vector, lab_color_matrix, K_L=1, K_C=1, K_H=1, K_1=0.045, K_2=0.015):
    return _run(1, lab_color_vector, lab_color_matrix, K_L, K_C, K_H, K_1, K_2)


def delta_e_cmc(lab_color_vector, lab_color_matrix, pl=2, pc=1):
    return _run(2, lab_color_vector, lab_color_matrix, pl, pc)


def delta_e_cie2000(lab_color_vector, lab_color_matrix, Kl=1, Kc=1, Kh=1):
    return _run(3, lab_color_vector, lab_color_matrix, Kl, Kc, Kh)
