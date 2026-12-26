"""haversine in Blood: distances on a sphere, and the point at a distance and direction."""
import ctypes
from enum import Enum
from math import pi

import mor_ffi

_lib = mor_ffi.Library("haversine")
_distance = _lib.scalar("haversine_distance", "f64 f64 f64 f64 f64 u64", "f64")
_vector = _lib.scalar("haversine_vector", "[f64] [f64] f64 bool bool mut[f64]")
_inverse = _lib.scalar("haversine_inverse", "f64 f64 f64 f64 bool mut[f64]")
_f64x2 = ctypes.c_double * 2
_AVG_EARTH_RADIUS_KM = 6371.0088


class Unit(str, Enum):
    KILOMETERS = "km"
    METERS = "m"
    MILES = "mi"
    NAUTICAL_MILES = "nmi"
    FEET = "ft"
    INCHES = "in"
    RADIANS = "rad"
    DEGREES = "deg"


class Direction(float, Enum):
    NORTH = 0.0
    NORTHEAST = pi * 0.25
    EAST = pi * 0.5
    SOUTHEAST = pi * 0.75
    SOUTH = pi
    SOUTHWEST = pi * 1.25
    WEST = pi * 1.5
    NORTHWEST = pi * 1.75


_RADIUS = {unit: _AVG_EARTH_RADIUS_KM * factor for unit, factor in {
    "km": 1.0, "m": 1000.0, "mi": 0.621371192, "nmi": 0.539956803, "ft": 3280.839895013, "in": 39370.078740158,
    "rad": 1 / _AVG_EARTH_RADIUS_KM, "deg": (1 / _AVG_EARTH_RADIUS_KM) * (180.0 / pi)}.items()}


def get_avg_earth_radius(unit):
    return _RADIUS[unit]


def haversine(point1, point2, unit=Unit.KILOMETERS, normalize=False, check=True):
    lat1, lng1 = point1
    lat2, lng2 = point2
    r = _distance(lat1, lng1, lat2, lng2, _RADIUS[unit], 2 if normalize else 1 if check else 0)
    if r < 0:
        raise ValueError("coordinates out of range" if r == -1.0 else "math domain error")
    return r


def haversine_vector(array1, array2, unit=Unit.KILOMETERS, comb=False, normalize=False, check=True):
    import numpy
    if normalize:
        raise mor_ffi.Unsupported("haversine_vector: normalize=True is not covered")
    a = numpy.atleast_2d(numpy.ascontiguousarray(array1, dtype=float))
    b = numpy.atleast_2d(numpy.ascontiguousarray(array2, dtype=float))
    if not comb and a.shape != b.shape:
        raise IndexError("When not in combination mode, arrays must be of same size.")
    if a.ndim != 2 or b.ndim != 2 or a.shape[1] != 2 or b.shape[1] != 2:
        raise mor_ffi.Unsupported("haversine_vector: the arrays need two columns")
    if check and not (len(a) and len(b)):
        raise ValueError("the arrays are empty")
    out = numpy.empty((len(b), len(a)) if comb else len(a))
    if _vector(*mor_ffi.view(a), *mor_ffi.view(b), _RADIUS[unit], comb, check, *mor_ffi.view(out)) < 0:
        raise ValueError("Latitude(s) or longitude(s) out of range")
    return out


def inverse_haversine(point, distance, direction, unit=Unit.KILOMETERS, normalize_output=False):
    lat, lng = point
    out = _f64x2()
    if _inverse(lat, lng, direction, distance / _RADIUS[unit], normalize_output, out, 2) < 0:
        raise ValueError("math domain error")
    return (out[0], out[1])
