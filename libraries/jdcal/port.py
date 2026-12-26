"""jdcal in Blood: Julian dates from calendar dates, and back."""
import array
import ctypes
import math
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("jdcal")
_from = _lib.scalar("jdcal_from", "i64 i64 i64 bool", "f64")
_to = _lib.scalar("jdcal_to", "f64 f64 bool mut[f64]")
_from_many = _lib.scalar("jdcal_from_many", "[i64] bool mut[f64]")
_f64x4 = ctypes.c_double * 4
MJD_0 = 2400000.5
MJD_JD2000 = 51544.5
_LIMIT = 10 ** 9


def is_leap(year):
    """Is year a leap year in the Gregorian calendar?"""
    # As in the original, the result can be a number that counts as true.
    return not math.fmod(year, 4) and (math.fmod(year, 100) or not math.fmod(year, 400))


def _jd(year, month, day, julian):
    year, month, day = int(year), int(month), int(day)
    if not (-_LIMIT < year < _LIMIT and -_LIMIT < month < _LIMIT and -_LIMIT < day < _LIMIT):
        raise mor_ffi.Unsupported("numbers from a thousand million on are not covered")
    return MJD_0, _from(year, month, day, julian)


def gcal2jd(year, month, day):
    return _jd(year, month, day, False)


def jcal2jd(year, month, day):
    return _jd(year, month, day, True)


def _date(jd1, jd2, julian):
    out = _f64x4()
    if _to(jd1, jd2, julian, out, 4) < 0:
        raise ValueError("cannot convert NaN or infinity to a date")
    year, month, day, part = out
    return int(year), int(month), int(day), part


def jd2gcal(jd1, jd2):
    return _date(jd1, jd2, False)


def jd2jcal(jd1, jd2):
    return _date(jd1, jd2, True)


def gcal2jd_many(dates):
    """Not in the original: the second part of the Julian date for a list of (year, month, day)."""
    flat = array.array("q", chain.from_iterable(dates))
    if len(flat) != 3 * len(dates) or flat and max(max(flat), -min(flat)) >= _LIMIT:
        raise ValueError("each date needs year, month and day below a thousand million")
    out = array.array("d", bytes(8 * len(dates)))
    if out:
        _from_many(*mor_ffi.view(flat), False, *mor_ffi.view(out))
    return out.tolist()
