"""humanize in Blood: `naturalsize`, `intcomma`, `intword`, `ordinal` and `apnumber`."""
import math
import re

import mor_ffi

_lib = mor_ffi.Library("humanize")
_size = _lib.function("humanize_size", "f64 u8 u64 mut[u8]")
_group = _lib.bytes_out("humanize_group", "[u8]", lambda n: n * 2)
_group_fixed = _lib.function("humanize_group_fixed", "f64 u64 mut[u8]")
_words = _lib.bytes_out("humanize_words", "[u8] bool u64", lambda n: n + 340)
_ordinal = _lib.bytes_out("humanize_ordinal", "[u8]", lambda n: n + 2)
_SMALL = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_FORMAT = re.compile(r"%\.(\d{1,2})f", re.ASCII)


def _decimals(format):
    m = _FORMAT.fullmatch(format)
    if not m:
        raise mor_ffi.Unsupported("a format other than %.<digits>f")
    return int(m[1])


def _run(f, *args):
    cap = 700
    out = mor_ffi.ctypes.create_string_buffer(cap)
    n = f(*args, out, cap)
    if n == 0:
        _lib.check()
    return out.raw[:n].decode()


def _special(x):
    return "NaN" if math.isnan(x) else "-Inf" if x < 0 else "+Inf"


def _whole(value):
    """The value as an int, or the text to return if it is not a number."""
    try:
        x = float(value)
        if not math.isfinite(x):
            return None, _special(x)
        return int(value), None
    except (TypeError, ValueError):
        return None, str(value)


def naturalsize(value, binary=False, gnu=False, format="%.1f"):
    x = float(value)
    if not math.isfinite(x):
        raise mor_ffi.Unsupported("infinity and NaN")
    return _run(_size, x, 2 if gnu else 1 if binary else 0, _decimals(format))


def intcomma(value, ndigits=None):
    try:
        if isinstance(value, str):
            value = value.replace(",", "")
            if not math.isfinite(float(value)):
                return _special(float(value))
            value = float(value) if "." in value else int(value)
        elif not isinstance(value, int) and not math.isfinite(float(value)):
            return _special(float(value))
    except (TypeError, ValueError):
        return str(value)
    if not isinstance(value, (int, float)):
        raise mor_ffi.Unsupported(f"numbers of type {type(value).__name__}")
    if ndigits is not None:
        if not 0 <= ndigits <= 60:
            raise mor_ffi.Unsupported("ndigits outside 0 to 60")
        return _run(_group_fixed, float(value), ndigits)
    return _group(str(int(value) if isinstance(value, int) else value).encode()).decode()


def intword(value, format="%.1f"):
    value, text = _whole(value)
    if value is None:
        return text
    return _words(str(abs(value)).encode(), value < 0, _decimals(format)).decode()


def ordinal(value, gender="male"):
    value, text = _whole(value)
    return text if value is None else _ordinal(str(value).encode()).decode()


def apnumber(value):
    value, text = _whole(value)
    if value is None:
        return text
    return _SMALL[value] if 0 <= value < 10 else str(value)
