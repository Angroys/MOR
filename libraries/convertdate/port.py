"""convertdate in Blood: dates in several calendars.

Each calendar is an object with the functions of the original's module, such as `hebrew.from_gregorian(2025, 1, 1)`.
"""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("convertdate")
_to_jd = _lib.scalar("convertdate_to_jd", "u64 i64 i64 i64", "f64")
_from_jd = _lib.scalar("convertdate_from_jd", "u64 f64 mut[i64]")
_convert = _lib.scalar("convertdate_convert", "u64 u64 i64 i64 i64 mut[i64]")
_i64x3 = ctypes.c_int64 * 3
_LIMIT = 10 ** 6


def _check(y, m, d):
    if not (type(y) is type(m) is type(d) is int):
        raise mor_ffi.Unsupported("only int is covered")
    if not (-_LIMIT < y < _LIMIT and -_LIMIT < m < _LIMIT and -_LIMIT < d < _LIMIT):
        raise mor_ffi.Unsupported("numbers from a million on are not covered")


class Calendar:
    """`fields` is 2 for the day of the year, which has no month."""

    def __init__(self, number, fields=3):
        self._number, self._fields = number, fields

    def to_jd(self, year, month, day=0):
        _check(year, month, day)
        jd = _to_jd(self._number, year, month, day)
        if jd != jd:
            raise ValueError(f"there is no such date: {year}, {month}, {day}")
        return jd

    def from_jd(self, jd):
        if jd != jd or abs(jd) == float("inf"):
            raise ValueError("cannot convert NaN or infinity to a date")
        if not -3e8 < jd < 3e8:
            raise mor_ffi.Unsupported("days this far away are not covered")
        out = _i64x3()
        if _from_jd(self._number, jd, out, 3) < 0:
            raise ValueError(f"day {jd} has no date in this calendar")
        return tuple(out[:self._fields])

    def _through(self, a, b, year, month, day, fields):
        _check(year, month, day)
        out = _i64x3()
        if _convert(a, b, year, month, day, out, 3) < 0:
            raise ValueError(f"there is no such date: {year}, {month}, {day}")
        return tuple(out[:fields])

    def from_gregorian(self, year, month, day):
        return self._through(0, self._number, year, month, day, self._fields)

    def to_gregorian(self, year, month, day=0):
        return self._through(self._number, 0, year, month, day, 3)


gregorian = Calendar(0)
julian = Calendar(1)
hebrew = Calendar(2)
islamic = Calendar(3)
indian_civil = Calendar(4)
coptic = Calendar(5)
ordinal = Calendar(6, 2)
iso = Calendar(7)
