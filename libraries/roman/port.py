"""roman in Blood: `toRoman` and `fromRoman`, and `toRomanMany` for a whole list."""
import array
import ctypes

import mor_ffi


class RomanError(Exception):
    pass


class OutOfRangeError(RomanError):
    pass


class NotIntegerError(RomanError):
    pass


class InvalidRomanNumeralError(RomanError):
    pass


_lib = mor_ffi.Library("roman")
_to = _lib.scalar("roman_to", "u32 mut[u8]")
_to_many = _lib.function("roman_to_many", "[u32] mut[u8]")
_from = _lib.scalar("roman_from", "[u8]")
_Buffer = ctypes.c_char * 16


def toRoman(n):
    if not isinstance(n, int):
        raise NotIntegerError("decimals cannot be converted")
    if not -1 < n < 5000:
        raise OutOfRangeError("number out of range (must be 0..4999)")
    out = _Buffer()
    size = _to(n, out, 16)
    return out.raw[:size].decode()


def toRomanMany(numbers):
    """The numerals of a list of integers. The original has no such function."""
    numbers = list(numbers)
    if not all(isinstance(n, int) for n in numbers):
        raise NotIntegerError("decimals cannot be converted")
    try:
        data = array.array("I", numbers)
    except OverflowError:
        raise OutOfRangeError("number out of range (must be 0..4999)") from None
    if not data:
        return []
    size = 17 * len(data)
    out = ctypes.create_string_buffer(size)
    n = _to_many(*mor_ffi.view(data), out, size)
    if n < 0:
        raise OutOfRangeError("number out of range (must be 0..4999)")
    if n == 0:
        _lib.check()
    return ctypes.string_at(out, n).decode().split(" ")


def fromRoman(s, special_case=True):
    s = s.strip()
    if not s:
        raise InvalidRomanNumeralError("Input cannot be blank")
    if special_case and s in ("N", "n"):
        return 0
    try:
        data = s.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None
    n = _from(data, len(data))
    if n < 0:
        raise InvalidRomanNumeralError(f"Invalid Roman numeral: {s}")
    return n
