"""area in Blood: the area of a GeoJSON geometry in square meters."""
import array
import json
from itertools import chain

import mor_ffi

_lib = mor_ffi.Library("area")
_total = _lib.scalar("area_total", "[f64] [u64] [u64]", "f64")
_PAIRS = {2}
_LISTS = (list, tuple)


def _polygons(polygons):
    points, rings, counts = array.array("d"), array.array("Q"), array.array("Q")
    for polygon in polygons:
        if not isinstance(polygon, _LISTS):
            raise AssertionError("a polygon must be a list")
        counts.append(len(polygon))
        for ring in polygon:
            if not isinstance(ring, _LISTS):
                raise AssertionError("a ring must be a list")
            if len(ring) <= 2:  # has no area, and the original does not look at its points
                rings.append(0)
                continue
            rings.append(len(ring))
            if set(map(len, ring)) != _PAIRS:
                ring = [(p[0], p[1]) for p in ring]
            points.extend(array.array("d", chain.from_iterable(ring)))
    if not rings:
        return 0
    result = _total(*mor_ffi.view(points), *mor_ffi.view(rings), *mor_ffi.view(counts))
    if result == float("-inf"):
        raise ValueError("math domain error")
    return result


def area(geometry):
    if isinstance(geometry, str):
        geometry = json.loads(geometry)
    if not isinstance(geometry, dict):
        raise AssertionError("the geometry must be a dict or JSON text")
    kind = geometry["type"]
    if kind == "Polygon":
        return _polygons([geometry["coordinates"]])
    if kind == "MultiPolygon":
        return _polygons(geometry["coordinates"])
    if kind == "GeometryCollection":
        return sum(area(g) for g in geometry["geometries"])
    return 0
