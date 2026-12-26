"""humanfriendly in Blood: formatting and parsing of sizes, lengths, numbers and time spans."""
import datetime
import math
import numbers

import mor_ffi

_lib = mor_ffi.Library("humanfriendly")
_size = _lib.function("humanfriendly_size", "f64 [u8] u64 u64 bool bool mut[u8]")
_length = _lib.function("humanfriendly_length", "f64 [u8] bool mut[u8]")
_round = _lib.function("humanfriendly_round", "f64 bool mut[u8]")
_span = _lib.function("humanfriendly_span", "[u8] bool u64 mut[u8]")
_number = _lib.bytes_out("humanfriendly_number", "[u8] u64")
_parse_size = _lib.function("humanfriendly_parse_size", "[u8] bool mut[f64] mut[u8]")
_parse_length = _lib.scalar("humanfriendly_parse_length", "[u8] mut[f64] mut[i64]")
_parse_span = _lib.scalar("humanfriendly_parse_span", "[u8] mut[f64]")
_double = mor_ffi.ctypes.c_double * 1
_int64 = mor_ffi.ctypes.c_int64 * 1


class InvalidSize(Exception):
    pass


class InvalidLength(Exception):
    pass


class InvalidTimespan(Exception):
    pass


def _run(f, *args):
    cap = 700
    out = mor_ffi.ctypes.create_string_buffer(cap)
    n = f(*args, out, cap)
    if n == 0:
        _lib.check()
    return n, out.raw[:max(n, 0)]


def _check(value):
    """Only finite int and float numbers of a usual size."""
    if type(value) not in (int, float):
        raise mor_ffi.Unsupported(f"numbers of type {type(value).__name__}")
    if not math.isfinite(value) or abs(value) > 1e300:
        raise mor_ffi.Unsupported("infinity, NaN and numbers over 1e300")
    return repr(value).encode()


def _ascii(text):
    try:
        return text.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("text outside ASCII") from None


def format_size(num_bytes, keep_width=False, binary=False):
    text = _check(num_bytes)
    whole = type(num_bytes) is int and num_bytes > 0
    return _run(_size, num_bytes, text, len(text), len(text) if whole else 0, num_bytes.bit_length() if whole else 0,
                bool(binary), bool(keep_width))[1].decode()


def format_length(num_metres, keep_width=False):
    text = _check(num_metres)
    return _run(_length, num_metres, text, len(text), bool(keep_width))[1].decode()


def format_number(number, num_decimals=2):
    if num_decimals < 0:
        raise mor_ffi.Unsupported("a negative number of decimals")
    return _number(str(float(number)).encode(), num_decimals).decode()


def round_number(count, keep_width=False):
    x = float(count)
    _check(x)
    return _run(_round, x, bool(keep_width))[1].decode()


def format_timespan(num_seconds, detailed=False, max_units=3):
    if isinstance(num_seconds, datetime.timedelta):
        num_seconds = num_seconds.total_seconds()
    if not isinstance(num_seconds, numbers.Number):
        raise ValueError(f"Failed to coerce value to number of seconds! ({num_seconds!r})")
    text = _check(num_seconds)
    if num_seconds < 60 and not detailed:
        count = round_number(num_seconds)
        return f"{count} second" if count == "1" else f"{count} seconds"
    if num_seconds < 0 or max_units < 0:
        raise mor_ffi.Unsupported("a negative time or number of units")
    n, out = _run(_span, text, len(text), bool(detailed), max_units)
    if n < 0:
        raise mor_ffi.Unsupported("a time of more than 18 digits")
    return out[:n - 1].decode()


def parse_size(size, binary=False):
    data = _ascii(size)
    number = _double()
    cap = len(data) + 40
    out = mor_ffi.ctypes.create_string_buffer(cap)
    n = _parse_size(data, len(data), bool(binary), number, 1, out, cap)
    if n < 0:
        raise InvalidSize(f"Failed to parse size! (input {size!r})")
    if n == 0:
        _lib.check()
    return int(out.raw[:n - 1]) if n > 1 else int(number[0])


def parse_length(length):
    data = _ascii(length)
    number, whole = _double(), _int64()
    if sum(c in b"0123456789" for c in data) > 15:
        raise mor_ffi.Unsupported("a length of more than 15 digits")
    kind = _parse_length(data, len(data), number, 1, whole, 1)
    if kind < 0:
        raise InvalidLength(f"Failed to parse length! (input {length!r})")
    return whole[0] if kind == 2 else number[0]


def parse_timespan(timespan):
    data = _ascii(timespan)
    number = _double()
    if _parse_span(data, len(data), number, 1) < 0:
        raise InvalidTimespan(f"Failed to parse timespan! (input {timespan!r})")
    return number[0]
