"""astral in Blood: times and position of the sun. The names are those of `astral` and `astral.sun`."""
import array
import ctypes
import datetime
import enum
import math
import re
import zoneinfo

import mor_ffi

_lib = mor_ffi.Library("astral")
_transit = _lib.scalar("astral_transit", "[f64] bool i64 i64 i64 i64 f64 bool bool")
_noon = _lib.scalar("astral_noon", "f64 i64 i64 i64 i64")
_midnight = _lib.scalar("astral_midnight", "f64 i64 i64 i64")
_position = _lib.scalar("astral_position", "[f64] i64 i64 i64 i64 f64 f64 bool mut[f64]")
_f64x2 = ctypes.c_double * 2
_NEVER = -2 ** 63
_UTC = datetime.timezone.utc
_DAY = datetime.timedelta(days=1)
_APPARENT_RADIUS = 32.0 / (60.0 * 2.0)
_DMS = re.compile(r"""(?P<deg>\d{1,3})[°]((?P<min>\d{1,2})[′'])?((?P<sec>\d{1,2})[″"])?(?P<dir>[NSEW])?""", re.IGNORECASE)


class Depression(enum.Enum):
    CIVIL = 6
    NAUTICAL = 12
    ASTRONOMICAL = 18


class SunDirection(enum.Enum):
    RISING = 1
    SETTING = -1


def dms_to_float(dms, limit=None):
    try:
        res = float(dms)
    except (ValueError, TypeError) as exc:
        m = _DMS.match(str(dms))
        if not m:
            raise ValueError("Unable to convert degrees/minutes/seconds to float") from exc
        res = float(m["deg"])
        if m["min"]:
            res += float(m["min"]) / 60
        if m["sec"]:
            res += float(m["sec"]) / 3600
        if (m["dir"] or "E").upper() in "SW":
            res = -res
    if limit is not None:
        if res > limit:
            res = limit
        elif res < -limit:
            res = -limit
    return res


class Observer:
    """A place. It cannot be changed, unlike in the original."""

    __slots__ = ("latitude", "longitude", "elevation", "_place", "_view", "_obscured")

    def __init__(self, latitude=51.4733, longitude=-0.0008333, elevation=0.0):
        put = object.__setattr__
        put(self, "latitude", dms_to_float(latitude, 90.0))
        put(self, "longitude", dms_to_float(longitude, 180.0))
        obscured = isinstance(elevation, tuple)
        elevation = (float(elevation[0]), float(elevation[1])) if obscured else float(elevation)
        put(self, "elevation", elevation)
        place = array.array("d", (self.latitude, self.longitude, *(elevation if obscured else (elevation, 0.0))))
        if not all(map(math.isfinite, place)):
            raise mor_ffi.Unsupported("NaN and infinity are not covered")
        put(self, "_place", place)
        put(self, "_view", place.buffer_info())
        put(self, "_obscured", obscured)

    def __setattr__(self, name, value):
        raise mor_ffi.Unsupported("an Observer cannot be changed, make a new one")

    def __eq__(self, other):
        if not isinstance(other, Observer):
            return NotImplemented
        return (self.latitude, self.longitude, self.elevation) == (other.latitude, other.longitude, other.elevation)

    __hash__ = None

    def __repr__(self):
        return f"Observer(latitude={self.latitude!r}, longitude={self.longitude!r}, elevation={self.elevation!r})"


class _Never(ValueError):
    pass


def _zone(tzinfo):
    return zoneinfo.ZoneInfo(tzinfo) if isinstance(tzinfo, str) else tzinfo


def _today(tzinfo):
    return datetime.datetime.now(_UTC).astimezone(tzinfo).date()


def _seconds(date):
    return date.hour * 3600 + date.minute * 60 + date.second if isinstance(date, datetime.datetime) else 0


def _time_of_transit(observer, date, zenith, direction, tzinfo, with_refraction=True):
    y, m, d = date.year, date.month, date.day
    micros = _transit(*observer._view, observer._obscured, y, m, d, _seconds(date), zenith, direction == SunDirection.SETTING,
                      bool(with_refraction))
    if micros == _NEVER:
        raise _Never("math domain error")
    t = datetime.datetime(y, m, d, tzinfo=_UTC) + datetime.timedelta(0, 0, micros)
    return t if tzinfo is _UTC else t.astimezone(tzinfo)


def _on_date(observer, date, tzinfo, zenith, direction, name):
    """The time on that date in the wanted time zone, for which the day in UTC may be another one."""
    t = _time_of_transit(observer, date, zenith, direction, tzinfo)
    found = t.date()
    if found != date:
        t = _time_of_transit(observer, date + _DAY if found < date else date - _DAY, zenith, direction, tzinfo)
        if t.date() != date:
            raise ValueError(f"Unable to find a {name} time on the date specified")
    return t


def _arguments(date, tzinfo):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    elif isinstance(date, datetime.datetime):
        tzinfo = date.tzinfo or tzinfo
        date = date.date()
    return date, tzinfo


def _twilight_edge(observer, date, depression, tzinfo, direction, name):
    date, tzinfo = _arguments(date, tzinfo)
    dep = depression.value if isinstance(depression, enum.Enum) else depression
    try:
        return _on_date(observer, date, tzinfo, 90.0 + dep, direction, name)
    except _Never as exc:
        raise ValueError(f"Sun never reaches {dep} degrees below the horizon, at this location.") from exc


def _horizon_edge(observer, date, tzinfo, direction, name):
    date, tzinfo = _arguments(date, tzinfo)
    try:
        return _on_date(observer, date, tzinfo, 90.0 + _APPARENT_RADIUS, direction, name)
    except _Never as exc:
        where = "below" if zenith(observer, noon(observer, date)) > 90.0 else "above"
        raise ValueError(f"Sun is always {where} the horizon on this day, at this location.") from exc


def dawn(observer, date=None, depression=Depression.CIVIL, tzinfo=_UTC):
    return _twilight_edge(observer, date, depression, tzinfo, SunDirection.RISING, "dawn")


def dusk(observer, date=None, depression=Depression.CIVIL, tzinfo=_UTC):
    return _twilight_edge(observer, date, depression, tzinfo, SunDirection.SETTING, "dusk")


def sunrise(observer, date=None, tzinfo=_UTC):
    return _horizon_edge(observer, date, tzinfo, SunDirection.RISING, "sunrise")


def sunset(observer, date=None, tzinfo=_UTC):
    return _horizon_edge(observer, date, tzinfo, SunDirection.SETTING, "sunset")


def _clock(date, seconds, tzinfo):
    t = datetime.datetime(date.year, date.month, date.day, tzinfo=_UTC) + datetime.timedelta(0, seconds)
    return t if tzinfo is _UTC else t.astimezone(tzinfo)


def noon(observer, date=None, tzinfo=_UTC):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    return _clock(date, _noon(observer.longitude, date.year, date.month, date.day, _seconds(date)), tzinfo)


def midnight(observer, date=None, tzinfo=_UTC):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    return _clock(date, _midnight(observer.longitude, date.year, date.month, date.day), tzinfo)


def zenith_and_azimuth(observer, dateandtime, with_refraction=True):
    t = utc = dateandtime
    zone = 0.0
    if t.tzinfo is not None:
        zone = -t.utcoffset().total_seconds() / 3600.0
        utc = t.astimezone(_UTC)
    out = _f64x2()
    _position(*observer._view, utc.year, utc.month, utc.day, _seconds(utc), t.hour * 60.0 + t.minute + t.second / 60.0, zone,
              bool(with_refraction), out, 2)
    return out[0], out[1]


def zenith(observer, dateandtime=None, with_refraction=True):
    return zenith_and_azimuth(observer, dateandtime or datetime.datetime.now(_UTC), with_refraction)[0]


def azimuth(observer, dateandtime=None):
    return zenith_and_azimuth(observer, dateandtime or datetime.datetime.now(_UTC))[1]


def elevation(observer, dateandtime=None, with_refraction=True):
    return 90.0 - zenith(observer, dateandtime, with_refraction)


def time_at_elevation(observer, elevation, date=None, direction=SunDirection.RISING, tzinfo=_UTC, with_refraction=True):
    if elevation > 90.0:
        elevation = 180.0 - elevation
        direction = SunDirection.SETTING
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    try:
        return _time_of_transit(observer, date, 90 - elevation, direction, tzinfo, with_refraction)
    except _Never as exc:
        raise ValueError(f"Sun never reaches an elevation of {elevation} degrees at this location.") from exc


def _period(observer, date, direction, tzinfo, first, second):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    a = _time_of_transit(observer, date, first, direction, tzinfo)
    if second is not None:
        b = _time_of_transit(observer, date, second, direction, tzinfo)
    else:
        b = (sunrise if direction == SunDirection.RISING else sunset)(observer, date, tzinfo).astimezone(tzinfo)
    return (a, b) if direction == SunDirection.RISING else (b, a)


def twilight(observer, date=None, direction=SunDirection.RISING, tzinfo=_UTC):
    return _period(observer, date, direction, tzinfo, 96.0, None)


def golden_hour(observer, date=None, direction=SunDirection.RISING, tzinfo=_UTC):
    return _period(observer, date, direction, tzinfo, 94.0, 84.0)


def blue_hour(observer, date=None, direction=SunDirection.RISING, tzinfo=_UTC):
    return _period(observer, date, direction, tzinfo, 96.0, 94.0)


def daylight(observer, date=None, tzinfo=_UTC):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    return sunrise(observer, date, tzinfo), sunset(observer, date, tzinfo)


def night(observer, date=None, tzinfo=_UTC):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    return dusk(observer, date, 6, tzinfo), dawn(observer, date + _DAY, 6, tzinfo)


def sun(observer, date=None, dawn_dusk_depression=Depression.CIVIL, tzinfo=_UTC):
    tzinfo = _zone(tzinfo)
    if date is None:
        date = _today(tzinfo)
    return {"dawn": dawn(observer, date, dawn_dusk_depression, tzinfo), "sunrise": sunrise(observer, date, tzinfo),
            "noon": noon(observer, date, tzinfo), "sunset": sunset(observer, date, tzinfo),
            "dusk": dusk(observer, date, dawn_dusk_depression, tzinfo)}
