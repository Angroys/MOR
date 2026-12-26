"""jenkspy in Blood: `jenks_breaks`."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("jenkspy")
_breaks = _lib.scalar("jenkspy_breaks", "mut[f64] u64 mut[u64]")
_view = mor_ffi.view


def jenks_breaks(values, n_classes):
    """The original returns NumPy numbers. This returns `int` if all values are, and `float` otherwise."""
    if not hasattr(values, "__iter__") or isinstance(values, (str, bytes)):
        raise TypeError("A sequence of numbers is expected")
    if isinstance(n_classes, float) and int(n_classes) == n_classes:
        n_classes = int(n_classes)
    if not isinstance(n_classes, int):
        raise TypeError(f"Number of class have to be a positive integer: found {type(n_classes)}")
    if getattr(values, "ndim", 1) != 1:
        raise ValueError("A 1D array is expected")
    whole = False
    if type(values).__module__ == "numpy":
        if values.dtype.kind not in "iuf":
            raise mor_ffi.Unsupported("only arrays of integers or floats")
        whole = values.dtype.kind != "f"
        data = array.array("d", values.astype("float64").tobytes())
    else:
        if not isinstance(values, (list, tuple, array.array)):
            raise mor_ffi.Unsupported("only lists, tuples and arrays")
        data = array.array("d", values)
        whole = not any(isinstance(v, float) for v in values)
    if not all(map(math.isfinite, data)):
        raise ValueError("All values have to be finite")
    if n_classes < 1:
        raise ValueError("Number of class have to be an integer greater than or equal to 1")
    if n_classes > len(data):
        raise ValueError("Number of class have to be smaller than or equal to the number of unique values")
    if whole and max(map(abs, data)) >= 2 ** 53:
        raise mor_ffi.Unsupported("only integers below 2**53")
    out = array.array("Q", bytes(8 * n_classes + 8))
    if _breaks(*_view(data), n_classes, *_view(out)) < 0:
        raise ValueError("Number of class have to be smaller than or equal to the number of unique values")
    found = [data[i] for i in out]
    return [int(v) for v in found] if whole else found
