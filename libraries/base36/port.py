"""base36 in Blood: `dumps` and `loads`."""
import sys

import mor_ffi

_lib = mor_ffi.Library("base36")
_dumps = _lib.bytes_out("base36_dumps", "[u8]")
_loads_small = _lib.scalar("base36_loads_small", "[u8]")
_loads = _lib.bytes_out("base36_loads", "[u8] u64")
_limit = getattr(sys, "get_int_max_str_digits", lambda: 0)


def dumps(number):
    if not isinstance(number, int):
        raise TypeError("number must be an integer")
    if number < 0:
        return "-" + dumps(-number)
    return _dumps(number.to_bytes((number.bit_length() + 7) // 8, "little")).decode("ascii")


def loads(value):
    if isinstance(value, str):
        if not value.isascii():
            raise mor_ffi.Unsupported("text outside ASCII")
        value = value.encode("ascii")
    elif not isinstance(value, (bytes, bytearray)):
        raise TypeError("int() can't convert non-string with explicit base")
    else:
        value = bytes(value)
    number = _loads_small(value, len(value))
    if number >= 0:
        return number
    data = _loads(value, _limit())
    number = int.from_bytes(data[1:], "little")
    return -number if data[:1] == b"-" else number
