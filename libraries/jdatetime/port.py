"""jdatetime in Blood: the `date` class for the Jalali (Persian) calendar."""
import ctypes
import datetime as py_datetime
import re

import mor_ffi

_lib = mor_ffi.Library("jdatetime")
_ymd = "i64 i64 i64 "
_to_jalali = _lib.scalar("jdatetime_to_jalali", _ymd + "mut[i64]")
_to_gregorian = _lib.scalar("jdatetime_to_gregorian", _ymd + "mut[i64]")
_ordinal = _lib.scalar("jdatetime_ordinal", _ymd)
_from_ordinal = _lib.scalar("jdatetime_from_ordinal", "i64 mut[i64]")
_week = _lib.scalar("jdatetime_week", _ymd + "mut[i64]")
_strftime = _lib.scalar("jdatetime_strftime", _ymd + "[u8] mut[u8]")
_i64x3 = ctypes.c_int64 * 3
MINYEAR = 1
MAXYEAR = 9377
timedelta = py_datetime.timedelta
_LENGTHS = (31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29)
_LEAP = frozenset((1, 5, 9, 13, 17, 22, 26, 30))
_ISO = re.compile(r"(\d{4})-?(\d{2})-?(\d{2})")


class date:
    __slots__ = ("year", "month", "day")
    resolution = timedelta(days=1)

    def __init__(self, year, month, day, locale=None):
        if locale is not None:
            raise mor_ffi.Unsupported("only the English names are covered")
        if not (isinstance(year, int) and isinstance(month, int) and isinstance(day, int)):
            raise TypeError("an integer is required")
        if not MINYEAR <= year <= MAXYEAR:
            raise ValueError("year is out of range")
        if not 1 <= month <= 12:
            raise ValueError("month must be in 1..12")
        if not 1 <= day <= _LENGTHS[month - 1] and not (month == 12 and day == 30 and year % 33 in _LEAP):
            raise ValueError("day is out of range for month")
        self.year, self.month, self.day = year, month, day

    @staticmethod
    def _convert(year, month, day):
        if not (type(year) is type(month) is type(day) is int):
            raise mor_ffi.Unsupported("only int is covered")
        out = _i64x3()
        if _to_jalali(year, month, day, out, 3) < 0:
            raise IndexError("month out of range")
        return date(*out)

    @staticmethod
    def fromgregorian(**kw):
        if kw.get("locale"):
            raise mor_ffi.Unsupported("only the English names are covered")
        if "date" in kw:
            d = kw["date"]
            try:
                return date._convert(d.year, d.month, d.day)
            except AttributeError:
                raise ValueError("When calling fromgregorian(date=) the parameter should be a date like object.")
        if "day" in kw and "month" in kw and "year" in kw:
            return date._convert(kw["year"], kw["month"], kw["day"])
        raise ValueError("fromgregorian needs date=, or year=, month= and day=")

    @staticmethod
    def today():
        return date.fromgregorian(date=py_datetime.date.today())

    @staticmethod
    def fromtimestamp(timestamp):
        return date.fromgregorian(date=py_datetime.date.fromtimestamp(timestamp))

    @classmethod
    def fromisoformat(cls, date_string):
        if not isinstance(date_string, str):
            raise TypeError("fromisoformat: argument must be str")
        m = _ISO.fullmatch(date_string)
        if not m:
            raise ValueError(f"Invalid isoformat string: {date_string!r}")
        return date(*map(int, m.groups()))

    @staticmethod
    def fromordinal(ordinal):
        if ordinal < 1:
            raise ValueError("ordinal must be >= 1")
        out = _i64x3()
        if _from_ordinal(ordinal, out, 3) < 0:
            raise ValueError("ordinal out of range")
        return date(*out)

    def togregorian(self):
        out = _i64x3()
        _to_gregorian(self.year, self.month, self.day, out, 3)
        return py_datetime.date(*out)

    def toordinal(self):
        return _ordinal(self.year, self.month, self.day)

    def isleap(self):
        return self.year % 33 in _LEAP

    def replace(self, year=0, month=0, day=0):
        return date(year or self.year, month or self.month, day or self.day)

    def yday(self):
        return sum(_LENGTHS[:self.month - 1]) + self.day

    def weekday(self):
        out = _i64x3()
        _week(self.year, self.month, self.day, out, 3)
        return out[0]

    def isoweekday(self):
        return self.weekday() + 1

    def weeknumber(self):
        out = _i64x3()
        _week(self.year, self.month, self.day, out, 3)
        return out[1]

    def isocalendar(self):
        out = _i64x3()
        _week(self.year, self.month, self.day, out, 3)
        return self.year, out[1], out[0] + 1

    def strftime(self, format):
        data = format.encode("utf-8", "surrogatepass")
        cap = 4 * len(data) + 64
        while True:
            out = (ctypes.c_char * cap)()
            n = _strftime(self.year, self.month, self.day, data, len(data), out, cap)
            if n <= cap:
                return ctypes.string_at(out, n).decode("utf-8", "surrogatepass")
            cap = n

    __format__ = strftime

    def isoformat(self):
        return self.strftime("%Y-%m-%d")

    __str__ = isoformat

    def ctime(self):
        return self.strftime("%c")

    def __repr__(self):
        return f"jdatetime.date({self.year}, {self.month}, {self.day})"

    def _moved(self, days):
        out = _i64x3()
        if _from_ordinal(self.toordinal() + days, out, 3) < 0:
            raise OverflowError("date value out of range")
        return date(*out)

    def __add__(self, other):
        return self._moved(other.days) if isinstance(other, timedelta) else NotImplemented

    __radd__ = __add__

    def __sub__(self, other):
        if isinstance(other, timedelta):
            return self._moved(-other.days)
        if isinstance(other, date):
            return timedelta(days=self.toordinal() - other.toordinal())
        if isinstance(other, py_datetime.date) and not isinstance(other, py_datetime.datetime):
            return self.togregorian() - other
        return NotImplemented

    def _key(self, other):
        if isinstance(other, py_datetime.date):
            other = date.fromgregorian(date=other)
        return (other.year, other.month, other.day) if isinstance(other, date) else None

    def __eq__(self, other):
        key = self._key(other)
        return key is not None and (self.year, self.month, self.day) == key

    def __lt__(self, other):
        key = self._key(other)
        return NotImplemented if key is None else (self.year, self.month, self.day) < key

    def __le__(self, other):
        key = self._key(other)
        return NotImplemented if key is None else (self.year, self.month, self.day) <= key

    def __gt__(self, other):
        key = self._key(other)
        return NotImplemented if key is None else (self.year, self.month, self.day) > key

    def __ge__(self, other):
        key = self._key(other)
        return NotImplemented if key is None else (self.year, self.month, self.day) >= key

    def __hash__(self):
        return hash(self.togregorian())


date.min = date(MINYEAR, 1, 1)
date.max = date(MAXYEAR, 12, 30)
