"""wcwidth in Blood: `wcwidth` and `wcswidth`."""
from operator import index

import mor_ffi

_lib = mor_ffi.Library("wcwidth")
_char = _lib.scalar("wcwidth_char", "u32 u32")
_text = _lib.scalar("wcwidth_text", "[u8] u32")


def _clamp(ambiguous_width):
    return min(max(index(ambiguous_width), 1), 2)


def wcwidth(wc, unicode_version="auto", ambiguous_width=1):
    return _char(ord(wc) if wc else 0, _clamp(ambiguous_width))


def wcswidth(pwcs, n=None, unicode_version="auto", ambiguous_width=1):
    if n is None:
        if pwcs.isascii() and pwcs.isprintable():
            return len(pwcs)
    else:
        pwcs = pwcs[:max(n, 0)]
    data = pwcs.encode("utf-8", "surrogatepass")
    return _text(data, len(data), _clamp(ambiguous_width))
