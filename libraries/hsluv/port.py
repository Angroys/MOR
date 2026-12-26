"""hsluv in Blood: RGB, hexadecimal and LCh colours to and from HSLuv and HPLuv."""
import array
import ctypes
import string

import mor_ffi

_lib = mor_ffi.Library("hsluv")
_convert = _lib.function("hsluv_convert", "u32 bool [f64] mut[f64]")
_Three = ctypes.c_double * 3


def _one(kind, soft, color):
    a, b, c = color
    out = _Three()
    n = _convert(kind, soft, _Three(a, b, c), 3, out, 3)
    if n <= 0:
        _lib.check()
        mor_ffi.refuse("hsluv_convert", n)
    return tuple(out)


def rgb_to_hsluv(rgb):
    return _one(0, False, rgb)


def rgb_to_hpluv(rgb):
    return _one(0, True, rgb)


def hsluv_to_rgb(hsl):
    return _one(1, False, hsl)


def hpluv_to_rgb(hsl):
    return _one(1, True, hsl)


def rgb_to_lch(rgb):
    return _one(2, False, rgb)


def lch_to_rgb(lch):
    return _one(3, False, lch)


def hsluv_to_lch(hsl):
    return _one(4, False, hsl)


def hpluv_to_lch(hsl):
    return _one(4, True, hsl)


def lch_to_hsluv(lch):
    return _one(5, False, lch)


def lch_to_hpluv(lch):
    return _one(5, True, lch)


def rgb_to_hsluv_many(values, soft=False):
    """Not in hsluv: converts a flat array.array("d") or NumPy array of RGB values in one call. `soft` is HPLuv."""
    out = array.array("d", bytes(8 * len(values)))
    n = _convert(0, soft, *mor_ffi.view(values), *mor_ffi.view(out))
    if n <= 0:
        _lib.check()
        mor_ffi.refuse("hsluv_convert", n)
    return out


def rgb_to_hex(rgb):
    return "#%s%s%s" % tuple("{:02x}".format(int((c * 255 + 0.5) // 1)) for c in (rgb[0], rgb[1], rgb[2]))


def hex_to_rgb(_hex):
    parts = _hex[1:3], _hex[3:5], _hex[5:7]
    for part in parts:
        if not part.isascii() or part.strip(string.hexdigits) and part.strip(string.hexdigits + string.whitespace + "+-_") == "":
            raise mor_ffi.Unsupported("only hexadecimal digits are covered")
    return tuple(int(part, 16) / 255.0 for part in parts)


def hsluv_to_hex(hsl):
    return rgb_to_hex(hsluv_to_rgb(hsl))


def hpluv_to_hex(hsl):
    return rgb_to_hex(hpluv_to_rgb(hsl))


def hex_to_hsluv(s):
    return rgb_to_hsluv(hex_to_rgb(s))


def hex_to_hpluv(s):
    return rgb_to_hpluv(hex_to_rgb(s))
