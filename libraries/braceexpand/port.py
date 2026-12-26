"""braceexpand in Blood: `braceexpand(pattern, escape=True)`."""
import mor_ffi

_lib = mor_ffi.Library("braceexpand")
_expand = _lib.function("braceexpand_expand", "[u8] bool u8 mut[u8]")


class UnbalancedBracesError(ValueError):
    pass


def braceexpand(pattern, escape=True):
    """An iterator over the expanded strings. They are all made at once."""
    if not pattern.isascii() and any(c.isdecimal() and c > "9" for c in pattern):
        raise mor_ffi.Unsupported("digits outside ASCII")
    for separator in "\n\0\x1f\x1e":
        if separator not in pattern:
            break
    else:
        raise mor_ffi.Unsupported("the pattern contains every separator that the port can use")
    try:
        data = pattern.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None
    cap = len(data) * 8 + 256
    while True:
        out = (mor_ffi.ctypes.c_char * cap)()
        n = _expand(data, len(data), bool(escape), ord(separator), out, cap) - 1
        if n <= cap:
            break
        cap = n
    if n == -1:
        _lib.check()
    if n == -2:
        raise UnbalancedBracesError(f"Unbalanced braces: '{pattern}'")
    if n < 0:
        raise mor_ffi.Unsupported("a number or a result that is too large")
    return iter(mor_ffi.ctypes.string_at(out, n).decode().split(separator))
