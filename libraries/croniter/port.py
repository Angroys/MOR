"""croniter in Blood: the next and previous times of a cron expression."""
import ctypes
import datetime
import math
import numbers
from time import time

import mor_ffi

_lib = mor_ffi.Library("croniter")
_parse = _lib.scalar("croniter_parse", "[u8] bool mut[u64]")
_find = _lib.scalar("croniter_find", "[u64] f64 i64 bool bool bool i64")
_State = ctypes.c_uint64 * 24
_NEVER = -2 ** 63
_UTC = datetime.timezone.utc
_EPOCH = datetime.datetime(1970, 1, 1)
_MICRO = datetime.timedelta(microseconds=1)
_ALIASES = {"@midnight": "0 0 * * *", "@hourly": "0 * * * *", "@daily": "0 0 * * *", "@weekly": "0 0 * * 0",
            "@monthly": "0 0 1 * *", "@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *"}


class CroniterError(ValueError):
    pass


class CroniterBadTypeRangeError(TypeError):
    pass


class CroniterBadCronError(CroniterError):
    pass


class CroniterBadDateError(CroniterError):
    pass


def _offset(tz):
    if tz is None:
        return 0
    if type(tz) is not datetime.timezone:
        raise mor_ffi.Unsupported("only datetime.timezone is covered, no zones with daylight saving time")
    offset = tz.utcoffset(None)
    if offset.microseconds:
        raise mor_ffi.Unsupported("only offsets in whole seconds are covered")
    return offset.days * 86400 + offset.seconds


def _read(expr, second_at_beginning, hash_id):
    if not isinstance(expr, str):
        raise CroniterBadTypeRangeError(f"expr_format must be a str, not {type(expr).__name__!r}")
    if hash_id is not None:
        raise mor_ffi.Unsupported("hash_id is not covered")
    alias = _ALIASES.get(expr.lower()) if expr[:1] == "@" else None
    data = (alias or expr).encode("utf-8", "surrogatepass")
    state = _State()
    code = _parse(data, len(data), bool(second_at_beginning) and alias is None, state, 24)
    if code == -2:
        raise mor_ffi.Unsupported("random fields are not covered")
    if code < 0:
        raise CroniterBadCronError(f"[{expr}] is not acceptable")
    return state


class croniter:
    def __init__(self, expr_format, start_time=None, ret_type=float, day_or=True, max_years_between_matches=None, is_prev=False,
                 hash_id=None, implement_cron_bug=False, second_at_beginning=False, expand_from_start_time=False):
        if expand_from_start_time:
            raise mor_ffi.Unsupported("expand_from_start_time is not covered")
        years = max_years_between_matches
        self._explicit = years is not None
        if years is None:
            years = 50
        elif isinstance(years, bool) or not isinstance(years, int):
            raise TypeError("max_years_between_matches must be an int >= 1 or None")
        elif years < 1:
            raise ValueError("max_years_between_matches must be an int >= 1 or None")
        self._years = min(years, 10000)
        self._ret_type = ret_type
        self._day_or = bool(day_or)
        self._bug = bool(implement_cron_bug)
        self._is_prev = is_prev
        self.tzinfo = None
        self._shift = 0
        self.set_current(time() if start_time is None else start_time)
        self._state = _read(expr_format, second_at_beginning, hash_id)

    def set_current(self, start_time, force=True):
        if force and start_time is not None:
            if isinstance(start_time, datetime.datetime):
                self._shift = _offset(start_time.tzinfo)
                self.tzinfo = start_time.tzinfo
                start_time = (start_time.replace(tzinfo=None) - _EPOCH).total_seconds() if not self._shift else \
                    self.datetime_to_timestamp(start_time)
            elif not isinstance(start_time, numbers.Real):
                raise CroniterBadTypeRangeError("start_time must be a datetime or a UNIX timestamp")
            elif not isinstance(start_time, (int, float)):
                raise mor_ffi.Unsupported("only int and float are covered")
            self.start_time = self.cur = start_time
        return self.cur

    @staticmethod
    def datetime_to_timestamp(d):
        if d.tzinfo is not None:
            d = d.replace(tzinfo=None) - d.utcoffset()
        return (d - _EPOCH).total_seconds()

    def timestamp_to_datetime(self, timestamp):
        d = datetime.datetime.fromtimestamp(timestamp, _UTC)
        return d.astimezone(self.tzinfo) if self.tzinfo else d.replace(tzinfo=None)

    def get_current(self, ret_type=None):
        if issubclass(ret_type or self._ret_type, datetime.datetime):
            return self.timestamp_to_datetime(self.cur)
        return self.cur

    def get_next(self, ret_type=None, start_time=None, update_current=True):
        return self._get_next(ret_type, start_time, False, update_current)

    def get_prev(self, ret_type=None, start_time=None, update_current=True):
        return self._get_next(ret_type, start_time, True, update_current)

    def _get_next(self, ret_type=None, start_time=None, is_prev=None, update_current=None):
        if start_time is not None:
            self.set_current(start_time)
        if is_prev is None:
            is_prev = self._is_prev
        self._is_prev = is_prev
        ret_type = ret_type or self._ret_type
        if not issubclass(ret_type, (float, datetime.datetime)):
            raise TypeError("Invalid ret_type, only 'float' or 'datetime' is acceptable.")
        found = _find(self._state, 24, self.cur, self._shift, is_prev, self._day_or, self._bug, self._years)
        if found == _NEVER:
            raise CroniterBadDateError("failed to find prev date" if is_prev else "failed to find next date")
        timestamp = float(found - self._shift)
        if update_current is None or update_current:
            self.cur = timestamp
        if issubclass(ret_type, datetime.datetime):
            return (_EPOCH + datetime.timedelta(0, found)).replace(tzinfo=self.tzinfo)
        return timestamp

    __next__ = next = _get_next

    def __iter__(self):
        return self

    def _all(self, is_prev, ret_type, start_time, update_current):
        try:
            while True:
                yield self._get_next(ret_type, start_time, is_prev, update_current)
                start_time = None
        except CroniterBadDateError:
            if not self._explicit:
                raise

    def all_next(self, ret_type=None, start_time=None, update_current=None):
        return self._all(False, ret_type, start_time, update_current)

    def all_prev(self, ret_type=None, start_time=None, update_current=None):
        return self._all(True, ret_type, start_time, update_current)

    def iter(self, *args, **kwargs):
        return (self.all_prev if self._is_prev else self.all_next)(*args, **kwargs)

    @classmethod
    def is_valid(cls, expression, hash_id=None, encoding="UTF-8", second_at_beginning=False, strict=False, strict_year=None,
                 day_or=True):
        if strict:
            raise mor_ffi.Unsupported("strict is not covered")
        try:
            _read(expression, second_at_beginning, hash_id)
        except (CroniterError, CroniterBadTypeRangeError):
            return False
        return True

    @classmethod
    def match(cls, cron_expression, testdate, day_or=True, second_at_beginning=False, precision_in_seconds=None, hash_id=None):
        return cls.match_range(cron_expression, testdate, testdate, day_or, second_at_beginning, precision_in_seconds, hash_id)

    @classmethod
    def match_range(cls, cron_expression, from_datetime, to_datetime, day_or=True, second_at_beginning=False,
                    precision_in_seconds=None, hash_id=None):
        if isinstance(to_datetime, (float, int)):
            to_datetime = datetime.datetime.fromtimestamp(to_datetime, _UTC).replace(tzinfo=None)
        if isinstance(from_datetime, (float, int)):
            from_datetime = datetime.datetime.fromtimestamp(from_datetime, _UTC).replace(tzinfo=None)
        cron = cls(cron_expression, to_datetime, datetime.datetime, day_or, second_at_beginning=second_at_beginning, hash_id=hash_id)
        end = cron.get_current()
        if not end.microsecond:
            end += _MICRO
        cron.set_current(end)
        try:
            found = cron.get_prev()
        except CroniterBadDateError:
            return False
        if precision_in_seconds is None:
            precision_in_seconds = 1 if cron._state[10] > 5 else 60
        return abs(end - found).total_seconds() < (to_datetime - from_datetime).total_seconds() + precision_in_seconds


def croniter_range(start, stop, expr_format, ret_type=None, day_or=True, exclude_ends=False, _croniter=None,
                   second_at_beginning=False, expand_from_start_time=False, hash_id=None):
    if _croniter:
        raise mor_ffi.Unsupported("another class is not covered")
    number = isinstance(start, (int, float))
    if number != isinstance(stop, (int, float)):
        raise CroniterBadTypeRangeError("The start and stop must be same type.")
    if number:
        start, stop = (datetime.datetime.fromtimestamp(t, _UTC).replace(tzinfo=None) for t in (start, stop))
    elif not (isinstance(start, datetime.datetime) and isinstance(stop, datetime.datetime)):
        raise mor_ffi.Unsupported("only datetime, int and float are covered")
    if ret_type is None:
        ret_type = float if number else datetime.datetime
    elif not (isinstance(ret_type, type) and issubclass(ret_type, (float, datetime.datetime))):
        raise TypeError("Invalid ret_type, only 'float' or 'datetime' is acceptable.")
    _offset(stop.tzinfo)
    forward = start < stop
    first = start
    if not exclude_ends:
        shift = _MICRO if forward else -_MICRO
        start -= shift
        stop += shift
    cron = croniter(expr_format, first, datetime.datetime, day_or, math.floor(abs(stop.year - start.year)) + 1,
                    second_at_beginning=second_at_beginning, expand_from_start_time=expand_from_start_time, hash_id=hash_id)
    cron.set_current(start)
    as_float = issubclass(ret_type, float)
    try:
        while True:
            d = cron._get_next(None, None, not forward)
            if not (d < stop if forward else d > stop):
                return
            yield cron.cur if as_float else d
    except CroniterBadDateError:
        return
