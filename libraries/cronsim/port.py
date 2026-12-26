"""cronsim in Blood: the iterator `CronSim`."""
import ctypes
import datetime

import mor_ffi

_lib = mor_ffi.Library("cronsim")
_parse = _lib.scalar("cronsim_parse", "[u8] mut[u64]")
_search = _lib.scalar("cronsim_search", "[u64] i64 bool")
_State = ctypes.c_uint64 * 13
_UTC = datetime.timezone.utc
_EPOCH = datetime.datetime(1970, 1, 1)
_delta = datetime.timedelta


class CronSimError(Exception):
    pass


class CronSim:
    LAST = -1000
    LAST_WEEKDAY = -1001

    def __init__(self, expr, dt, reverse=False):
        zone = dt.tzinfo
        if zone is not None and zone is not _UTC:
            if type(zone) is not datetime.timezone:
                raise mor_ffi.Unsupported("only datetime.timezone is covered, no zones with daylight saving time")
            if not 60 <= dt.year <= 9940:
                raise mor_ffi.Unsupported("with an offset, only the years 60 to 9940 are covered")
        since = dt.replace(tzinfo=None) - _EPOCH
        self._back = bool(reverse)
        self._skip = bool(reverse and dt.microsecond)
        self._at = since.days * 86400 + since.seconds
        self._base = _EPOCH.replace(tzinfo=zone)
        self.tick_direction = -1 if reverse else 1
        self.parts = expr.upper().split()
        if len(self.parts) == 5:
            self.parts.insert(0, "0")
        if len(self.parts) != 6:
            raise CronSimError("Wrong number of fields")
        data = " ".join(self.parts).encode("utf-8", "surrogatepass")
        self._state = _State()
        if _parse(data, len(data), self._state, 13) != 1:
            raise CronSimError(f"Bad expression {expr!r}")

    def __iter__(self):
        return self

    def __next__(self):
        if self._skip:
            self._skip = False
        else:
            self._at += self.tick_direction
        found = _search(self._state, 13, self._at, self._back)
        self._at = found >> 2
        if found & 3 == 1:
            return self._base + _delta(0, self._at)
        if found & 3 == 2:
            raise StopIteration
        raise OverflowError("date value out of range")

    def explain(self):
        raise mor_ffi.Unsupported("explain is not covered")
