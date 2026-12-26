"""pymorton in Blood: Morton codes for two or three integers and for coordinates."""
import array

import mor_ffi

_lib = mor_ffi.Library("pymorton")
_i2 = _lib.scalar("pymorton_interleave2", "u64 u64", "u64")
_i3 = _lib.scalar("pymorton_interleave3", "u64 u64 u64", "u64")
_d2 = _lib.scalar("pymorton_deinterleave2", "u64", "u64")
_d3 = _lib.scalar("pymorton_deinterleave3", "u64", "u64")
_many = _lib.scalar("pymorton_interleave2_many", "[i64] mut[i64]")
_latlng = _lib.function("pymorton_interleave_latlng", "f64 f64 mut[u8]")
_unlatlng = _lib.scalar("pymorton_deinterleave_latlng", "[u8] mut[f64]")


def _integers(args, n, usage):
    if len(args) != n:
        raise ValueError(usage)
    for a in args:
        if not isinstance(a, int):
            raise ValueError("Supplied arguments contain a non-integer!")


def interleave2(*args):
    _integers(args, 2, "Usage: interleave2(x, y)")
    return _i2(args[0] & 0xffff, args[1] & 0xffff)


def interleave3(*args):
    _integers(args, 3, "Usage: interleave3(x, y, z)")
    return _i3(args[0] & 0x3ff, args[1] & 0x3ff, args[2] & 0x3ff)


def interleave(*args):
    if not 2 <= len(args) <= 3:
        raise ValueError("You must supply two or three integers to interleave!")
    return interleave2(*args) if len(args) == 2 else interleave3(*args)


def deinterleave2(n):
    _integers((n,), 1, "")
    r = _d2(n & 0xffffffff)
    return r & 0xffff, r >> 16


def deinterleave3(n):
    _integers((n,), 1, "")
    r = _d3(n & 0x3fffffff)
    return r & 0x3ff, (r >> 10) & 0x3ff, r >> 20


def interleave2_many(points):
    """Not in pymorton: the codes of a list of (x, y), or of an array.array("q") with x, y, x, y ..."""
    if not isinstance(points, array.array):
        points = array.array("q", [v for p in points for v in p])
    if points.typecode != "q" or len(points) % 2:
        raise ValueError("expected pairs of integers")
    out = array.array("q", bytes(4 * len(points)))
    if out:
        _many(*mor_ffi.view(points), *mor_ffi.view(out))
    return out.tolist()


def interleave_latlng(lat, lng):
    if not isinstance(lat, float) or not isinstance(lng, float):
        raise ValueError("Supplied arguments must be of type float!")
    out = bytearray(32)
    buf = array.array("B", out)
    _latlng(lat, lng, *mor_ffi.view(buf))
    return buf.tobytes().decode("ascii")


def deinterleave_latlng(n):
    if not isinstance(n, str) or not n.isascii():
        raise mor_ffi.Unsupported("only a text of ASCII digits")
    out = array.array("d", (0.0, 0.0))
    if _unlatlng(n.encode("ascii"), len(n), *mor_ffi.view(out)) < 0:
        raise ValueError("the code may contain only digits")
    return round(out[0], 6), round(out[1], 6)
