"""jsmin in Blood: `jsmin(js, quote_chars=...)`."""
import mor_ffi

_lib = mor_ffi.Library("jsmin")
_minify = _lib.function("jsmin_minify", "[u8] [u8] mut[u8]")


def jsmin(js, *, quote_chars="'\""):
    try:
        data = js.encode()
        quotes = quote_chars.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates, or quote characters outside ASCII") from None
    if not quotes:
        raise mor_ffi.Unsupported("no quote characters")
    cap = len(data) * 2 + 64  # the output is hardly ever longer than the input
    out = (mor_ffi.ctypes.c_char * cap)()
    n = _minify(data, len(data), quotes, len(quotes), out, cap)
    if n > cap:
        cap = n
        out = (mor_ffi.ctypes.c_char * cap)()
        n = _minify(data, len(data), quotes, len(quotes), out, cap)
    if n < 0:
        mor_ffi.refuse("jsmin: a block comment without an end", n)
    if n == 0:
        _lib.check()
    return mor_ffi.ctypes.string_at(out, n).decode()
