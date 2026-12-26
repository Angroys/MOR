"""rdp in Blood: fewer points for a line that looks the same."""
import array
import ctypes
from itertools import chain, compress

import mor_ffi

_lib = mor_ffi.Library("rdp")
_mask = _lib.scalar("rdp_mask", "[f64] u64 f64 mut[u8]")
_NUMBERS = {int, float}
_LARGE = 2 ** 26  # up to here, whole numbers give the same products as floats


def _keep(flat, n, dim, epsilon):
    if not epsilon >= 0:
        raise mor_ffi.Unsupported("epsilon must be 0 or more")
    if dim not in (2, 3):
        raise mor_ffi.Unsupported("points need 2 or 3 numbers")
    mask = bytearray(n)
    _mask(*mor_ffi.view(flat), dim, epsilon, (ctypes.c_char * n).from_buffer(mask), n)
    return mask


def rdp(M, epsilon=0, dist=None, algo="iter", return_mask=False):
    if dist is not None:
        raise mor_ffi.Unsupported("another distance function is not covered")
    if algo not in ("iter", "rec"):
        raise TypeError("algo must be 'iter' or 'rec'")
    if algo == "rec" and return_mask:
        raise NotImplementedError('return_mask=True not supported with algo="rec"')
    if hasattr(M, "dtype"):
        import numpy
        if M.ndim != 2 or not len(M) or M.dtype.kind not in "if":
            raise mor_ffi.Unsupported("the array needs two dimensions, points and numbers")
        if M.dtype != float and abs(M).max() > _LARGE:
            raise mor_ffi.Unsupported("numbers this large need float64")
        mask = _keep(numpy.ascontiguousarray(M, dtype=float), len(M), M.shape[1], epsilon)
        mask = numpy.frombuffer(mask, dtype=bool)
        if return_mask:
            return mask
        return M[[0, 0]] if algo == "rec" and len(M) == 1 else M[mask]
    if not len(M):
        if algo == "rec":
            raise IndexError("no points")
        return []
    dims = set(map(len, M))
    if len(dims) != 1:
        raise ValueError("all points need the same number of coordinates")
    kinds = set(map(type, chain.from_iterable(M)))
    if not kinds <= _NUMBERS:
        raise mor_ffi.Unsupported("only int and float are covered")
    flat = array.array("d", chain.from_iterable(M))
    if kinds == {int} and max(max(flat), -min(flat)) > _LARGE:
        raise mor_ffi.Unsupported("numbers this large need float")
    mask = _keep(flat, len(M), dims.pop(), epsilon)
    if return_mask:
        return [m == 1 for m in mask]
    kept = compress(M, mask)
    result = [list(map(float, p)) for p in kept] if float in kinds else [list(p) for p in kept]
    return result * 2 if algo == "rec" and len(M) == 1 else result
