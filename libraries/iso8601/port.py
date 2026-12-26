"""iso8601 in Blood: `parse_date` and `is_iso8601`."""
import ctypes
import datetime

import mor_ffi

_lib = mor_ffi.Library("iso8601")
_parse = _lib.scalar("iso8601_parse", "[u8] mut[i64]")
_Out = ctypes.c_int64 * 11

UTC = datetime.timezone.utc


class ParseError(ValueError):
    pass


def FixedOffset(offset_hours, offset_minutes, name):
    return datetime.timezone(datetime.timedelta(hours=offset_hours, minutes=offset_minutes), name)


def _read(datestring):
    if not isinstance(datestring, str):
        raise ParseError("expected string or bytes-like object")
    data = datestring.encode("utf-8", "surrogatepass")
    out = _Out()
    return out if _parse(data, len(data), out, 11) == 11 else None


def parse_date(datestring, default_timezone=UTC):
    out = _read(datestring)
    if out is None:
        raise ParseError(f"Unable to parse date string {datestring!r}")
    year, month, day, hour, minute, second, micro, zone, negative, zone_hour, zone_minute = out
    try:
        if zone == 0:
            tz = default_timezone
        elif zone == 1:
            tz = UTC
        elif negative:
            tz = FixedOffset(-zone_hour, -zone_minute, f"-{zone_hour:02d}:{zone_minute:02d}")
        else:
            tz = FixedOffset(zone_hour, zone_minute, f"+{zone_hour:02d}:{zone_minute:02d}")
        return datetime.datetime(year, month, day, hour, minute, second, micro, tz)
    except Exception as e:
        raise ParseError(e)


def is_iso8601(datestring):
    return _read(datestring) is not None
