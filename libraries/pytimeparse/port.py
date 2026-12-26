"""pytimeparse in Blood: seconds from text such as "1h 32m" or "4:13"."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("pytimeparse")
_parse = _lib.scalar("pytimeparse_parse", "[u8] bool mut[f64]")
_f64x1 = ctypes.c_double * 1


def timeparse(sval, granularity="seconds"):
    if not sval.isascii():
        raise mor_ffi.Unsupported("only ASCII text is covered")
    text, sign = sval.lstrip(), 1
    if text[:1] in ("+", "-"):
        sign = -1 if text[0] == "-" else 1
        text = text[1:].lstrip()
    data, out = text.encode("ascii"), _f64x1()
    kind = _parse(data, len(data), granularity == "minutes", out, 1)
    if kind == 0:
        return None
    if kind < 0:
        mor_ffi.refuse("pytimeparse_parse", kind)
    return sign * (int(out[0]) if kind == 1 else out[0])


parse = timeparse
