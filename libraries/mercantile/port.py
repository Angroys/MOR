"""mercantile in Blood: web map tiles, their bounds and their quadkeys."""
import array
import ctypes
import warnings
from collections import namedtuple
from collections.abc import Sequence
from functools import lru_cache
from itertools import repeat

import mor_ffi

_lib = mor_ffi.Library("mercantile")
_xyz = "i64 i64 i64 "
_tile = _lib.scalar("mercantile_tile", "f64 f64 i64 bool mut[i64]")
_bounds = _lib.scalar("mercantile_bounds", _xyz + "mut[f64]")
_xy_bounds = _lib.scalar("mercantile_xy_bounds", _xyz + "mut[f64]")
_xy = _lib.scalar("mercantile_xy", "f64 f64 bool mut[f64]")
_lnglat = _lib.scalar("mercantile_lnglat", "f64 f64 bool mut[f64]")
_quadkey = _lib.scalar("mercantile_quadkey", _xyz + "mut[u8]")
_from_quadkey = _lib.scalar("mercantile_from_quadkey", "[u8] mut[i64]")
_neighbors = _lib.scalar("mercantile_neighbors", _xyz + "mut[i64]")
_children = _lib.scalar("mercantile_children", _xyz + "i64 mut[i64]")
_range = _lib.scalar("mercantile_range", "f64 f64 f64 f64 i64 mut[i64]")
_bounding = _lib.scalar("mercantile_bounding_tile", "f64 f64 f64 f64 bool mut[i64]")
_simplify = _lib.scalar("mercantile_simplify", "mut[i64]")
_f64x2, _f64x4 = ctypes.c_double * 2, ctypes.c_double * 4
_i64x3, _i64x4, _i64x24 = ctypes.c_int64 * 3, ctypes.c_int64 * 4, ctypes.c_int64 * 24
MAX_ZOOM = 30

LngLat = namedtuple("LngLat", ["lng", "lat"])
LngLatBbox = namedtuple("LngLatBbox", ["west", "south", "east", "north"])
Bbox = namedtuple("Bbox", ["left", "bottom", "right", "top"])


class MercantileError(Exception):
    pass


class InvalidLatitudeError(MercantileError):
    pass


class InvalidZoomError(MercantileError):
    pass


class ParentTileError(MercantileError):
    pass


class QuadKeyError(MercantileError):
    pass


class TileArgParsingError(MercantileError):
    pass


@lru_cache(maxsize=64)
def minmax(zoom):
    if int(zoom) != zoom or zoom < 0:
        raise InvalidZoomError("zoom must be a positive integer")
    return (0, 2 ** zoom - 1)


class Tile(namedtuple("Tile", ["x", "y", "z"])):
    def __new__(cls, x, y, z):
        lo, hi = minmax(z)
        if not lo <= x <= hi or not lo <= y <= hi:
            warnings.warn("Mercantile 2.0 will require tile x and y to be within the range (0, 2 ** zoom)", FutureWarning)
        return tuple.__new__(cls, (x, y, z))


_make = Tile._make  # for tiles that are known to be valid


def _parse(args):
    if len(args) == 1:
        args = args[0]
    if len(args) != 3:
        raise TileArgParsingError("the tile argument may have 1 or 3 values. Note that zoom is a keyword-only argument")
    return args if type(args) is Tile else Tile(*args)


def _whole(tile, limit=MAX_ZOOM):
    """The tile, if the port covers it."""
    x, y, z = tile
    if not (type(x) is type(y) is type(z) is int):
        raise mor_ffi.Unsupported("tiles need whole numbers")
    if z > limit or not (-2 ** 40 < x < 2 ** 40 and -2 ** 40 < y < 2 ** 40):
        raise mor_ffi.Unsupported(f"only zoom 0 to {limit} is covered")
    return tile


def _zoom(z):
    minmax(z)
    if type(z) is not int or z > MAX_ZOOM:
        raise mor_ffi.Unsupported(f"only zoom 0 to {MAX_ZOOM} is covered")
    return z


def _tiles(numbers):
    return list(map(_make, zip(numbers[0::3], numbers[1::3], numbers[2::3])))


def ul(*tile):
    return LngLat(*bounds(*tile)[0::3])


def bounds(*tile):
    out = _f64x4()
    _bounds(*_whole(_parse(tile)), out, 4)
    return LngLatBbox._make(out)


def xy_bounds(*tile):
    out = _f64x4()
    _xy_bounds(*_whole(_parse(tile)), out, 4)
    return Bbox._make(out)


def xy(lng, lat, truncate=False):
    out = _f64x2()
    _xy(lng, lat, truncate, out, 2)
    return tuple(out)


def lnglat(x, y, truncate=False):
    out = _f64x2()
    if _lnglat(x, y, truncate, out, 2) < 0:
        raise OverflowError("math range error")
    return LngLat._make(out)


def tile(lng, lat, zoom, truncate=False):
    out = _i64x3()
    if _tile(lng, lat, _zoom(zoom), truncate, out, 3) < 0:
        raise InvalidLatitudeError(f"Y can not be computed: lat={lat!r}")
    return _make(out)


def quadkey(*tile):
    x, y, z = _whole(_parse(tile))
    out = ctypes.create_string_buffer(z or 1)
    _quadkey(x, y, z, out, z)
    return out.raw[:z].decode("ascii")


def quadkey_to_tile(qk):
    if len(qk) > MAX_ZOOM:
        raise mor_ffi.Unsupported(f"only zoom 0 to {MAX_ZOOM} is covered")
    data, out = qk.encode("utf-8"), _i64x3()
    if _from_quadkey(data, len(data), out, 3) < 0:
        raise QuadKeyError(f"Unexpected quadkey digit in {qk!r}")
    return _make(out)


def neighbors(*tile):
    out = _i64x24()
    n = _neighbors(*_whole(_parse(tile)), out, 24)
    return _tiles(out[:n])


def parent(*tile, **kwargs):
    x, y, z = tile = _parse(tile)
    if z == 0:
        return None
    zoom = kwargs.get("zoom")
    if zoom is not None and (z <= zoom or zoom != int(zoom)):
        raise InvalidZoomError("zoom must be an integer and less than that of the input tile")
    if x != int(x) or y != int(y) or z != int(z):
        raise ParentTileError("the parent of a non-integer tile is undefined")
    up = 1 if zoom is None else z - max(zoom, 0)
    if zoom is not None and zoom < 0:
        raise InvalidZoomError("zoom must be a positive integer")
    _whole(tile)
    # One shift is all there is to do, so this one does not call Blood.
    return Tile(x >> up, y >> up, z - up)


def children(*tile, **kwargs):
    x, y, z = tile = _parse(tile)
    zoom = kwargs.get("zoom")
    if zoom is not None and (z > zoom or zoom != int(zoom)):
        raise InvalidZoomError("zoom must be an integer and greater than that of the input tile")
    _whole(tile)
    levels = 1 if zoom is None else int(zoom) - z
    if z + levels > MAX_ZOOM or levels > 11:
        raise mor_ffi.Unsupported(f"only zoom 0 to {MAX_ZOOM} and 11 levels at once are covered")
    out = array.array("q", bytes(24 * 4 ** levels))
    _children(x, y, z, levels, *mor_ffi.view(out))
    return _tiles(out)


def _cut(lng, lat):
    return min(max(lng, -180.0), 180.0), min(max(lat, -90.0), 90.0)


def tiles(west, south, east, north, zooms, truncate=False):
    if truncate:
        west, south = _cut(west, south)
        east, north = _cut(east, north)
    if west > east:
        boxes = [(-180.0, south, east, north), (west, south, 180.0, north)]
    else:
        boxes = [(west, south, east, north)]
    if not isinstance(zooms, Sequence):
        zooms = [zooms]
    out = _i64x4()
    for box in boxes:
        for z in zooms:
            if _range(*box, _zoom(z), out, 4) < 0:
                raise InvalidLatitudeError(f"no tiles can be computed for {box}")
            x0, x1, y0, y1 = out
            for x in range(x0, x1 + 1):
                yield from map(_make, zip(repeat(x), range(y0, y1 + 1), repeat(z)))


def bounding_tile(*bbox, **kwds):
    if len(bbox) == 2:
        bbox += bbox
    w, s, e, n = bbox
    out = _i64x3()
    if _bounding(w, s, e, n, bool(kwds.get("truncate")), out, 3) < 0:
        raise ValueError("cannot convert float NaN to integer")
    return _make(out)


def simplify(tiles):
    flat = array.array("q")
    for t in tiles:
        x, y, z = _whole(t, 28)
        if z < 0 or not (0 <= x < 1 << z and 0 <= y < 1 << z):
            raise mor_ffi.Unsupported("tiles outside the map are not covered")
        flat.extend((x, y, z))
    if not flat:
        return set()
    n = _simplify(*mor_ffi.view(flat))
    return set(_tiles(flat[:n]))
