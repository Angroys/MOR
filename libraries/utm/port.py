"""utm in Blood: from latitude and longitude to UTM and back, for numbers and NumPy arrays."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("utm")
_from = _lib.scalar("utm_from_latlon", "f64 f64 i64 u64 mut[f64]")
_to = _lib.scalar("utm_to_latlon", "f64 f64 i64 bool bool mut[f64]")
_from_many = _lib.scalar("utm_from_many", "[f64] [f64] i64 u64 mut[f64] mut[f64]")
_to_many = _lib.scalar("utm_to_many", "[f64] [f64] i64 bool bool mut[f64] mut[f64]")
_f64x2 = ctypes.c_double * 2
ZONE_LETTERS = "CDEFGHJKLMNPQRSTUVWXX"


class OutOfRangeError(ValueError):
    pass


_ERRORS = {-1: "latitude out of range (must be between 80 deg S and 84 deg N)",
           -2: "longitude out of range (must be between 180 deg W and 180 deg E)",
           -3: "zone number out of range (must be between 1 and 60)",
           -4: "easting out of range (must be between 100,000 m and 999,999 m)",
           -5: "northing out of range (must be between 0 m and 10,000,000 m)"}


def _fail(code):
    if code == -7:
        raise mor_ffi.Unsupported("places within about one degree of a pole are not covered")
    if code == -6:
        raise ValueError("latitudes must all have the same sign")
    raise OutOfRangeError(_ERRORS[code])


def _check_letter(letter):
    if not "C" <= letter.upper() <= "X" or letter.upper() in ("I", "O"):
        raise OutOfRangeError("zone letter out of range (must be between C and X)")


def latitude_to_zone_letter(latitude):
    if hasattr(latitude, "flat"):
        latitude = latitude.flat[0]
    return ZONE_LETTERS[int(latitude + 80) >> 3] if -80 <= latitude <= 84 else None


def _columns(a, b):
    """Two contiguous float arrays of one shape if one of the arguments is an array, else None."""
    if not (hasattr(a, "ndim") and a.ndim or hasattr(b, "ndim") and b.ndim):
        return None
    import numpy
    a, b = numpy.broadcast_arrays(numpy.asarray(a, dtype=float), numpy.asarray(b, dtype=float))
    if not a.size:
        raise ValueError("the arrays are empty")
    return numpy.ascontiguousarray(a), numpy.ascontiguousarray(b), numpy.empty(a.shape), numpy.empty(a.shape)


def from_latlon(latitude, longitude, force_zone_number=None, force_zone_letter=None, force_northern=None):
    if force_zone_letter and force_northern is not None:
        raise ValueError("set either force_zone_letter or force_northern, but not both")
    if force_zone_number is None:
        zone = 0
    else:
        if type(force_zone_number) is not int:
            raise mor_ffi.Unsupported("the zone number must be an int")
        if not 1 <= force_zone_number <= 60:
            _fail(-3)
        if force_zone_letter:
            _check_letter(force_zone_letter)
        zone = force_zone_number
    if force_northern is not None:
        half = 1 if force_northern else 2
    elif force_zone_letter is not None:
        half = 1 if force_zone_letter.upper() >= "N" else 2
    else:
        half = 0
    columns = _columns(latitude, longitude)
    if columns:
        a, b, x, y = (mor_ffi.view(c) for c in columns)
        zone = _from_many(*a, *b, zone, half, *x, *y)
        easting, northing = columns[2:]
    else:
        out = _f64x2()
        zone = _from(latitude, longitude, zone, half, out, 2)
        easting, northing = out
    if zone < 0:
        _fail(zone)
    return easting, northing, zone, force_zone_letter if half else latitude_to_zone_letter(latitude)


def to_latlon(easting, northing, zone_number, zone_letter=None, northern=None, strict=True):
    if not zone_letter and northern is None:
        raise ValueError("either zone_letter or northern needs to be set")
    if zone_letter and northern is not None:
        raise ValueError("set either zone_letter or northern, but not both")
    if type(zone_number) is not int:
        raise mor_ffi.Unsupported("the zone number must be an int")
    if zone_letter:
        _check_letter(zone_letter)
        northern = zone_letter.upper() >= "N"
    columns = _columns(easting, northing)
    if columns:
        a, b, x, y = (mor_ffi.view(c) for c in columns)
        code = _to_many(*a, *b, zone_number, bool(northern), bool(strict), *x, *y)
        result = columns[2:]
    else:
        out = _f64x2()
        code = _to(easting, northing, zone_number, bool(northern), bool(strict), out, 2)
        result = tuple(out)
    if code < 0:
        _fail(code)
    return result
