import json
import math
import random

from area import area
import mor_ffi

port = mor_ffi.load("area")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "geo",
    "purpose": "Area of a GeoJSON shape on the globe",
    "license": "BSD-2-Clause",
    "url": "https://github.com/scisco/area",
    "covers": "`area` for `Polygon`, `MultiPolygon` and `GeometryCollection`, as a dict or as JSON text",
    "limits": "Equal to the original within a relative difference of 1e-12. Reading the coordinates out of Python lists takes "
              "most of the time.",
}


def shape(rng, n):
    lon, lat, r = rng.uniform(-170, 170), rng.uniform(-70, 70), rng.uniform(0.01, 8)
    ring = [[lon + r * math.cos(2 * math.pi * i / n), lat + r * math.sin(2 * math.pi * i / n)] for i in range(n)]
    return ring + [ring[0]]


def cases():
    rng = random.Random(1)
    square = [[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]
    shapes = [
        {"type": "Polygon", "coordinates": []}, {"type": "Polygon", "coordinates": [[]]},
        {"type": "Polygon", "coordinates": [[[1, 2], [3]]]}, {"type": "Polygon", "coordinates": [[[1, 2], [3], [4, 5]]]},
        {"type": "Polygon", "coordinates": [square]}, {"type": "Polygon", "coordinates": [square, square]},
        {"type": "Polygon", "coordinates": [[[x, y, 9] for x, y in square]]}, {"type": "Point", "coordinates": [1, 2]},
        {"type": "MultiPolygon", "coordinates": []}, {"type": "MultiPolygon", "coordinates": [[square], [square, square]]},
        {"type": "GeometryCollection", "geometries": []}, {"coordinates": []}, {"type": "Polygon"}, [1], None, "{", '"x"',
        {"type": "Polygon", "coordinates": "ab"}, {"type": "Polygon", "coordinates": [[["a", "b"]] * 4]},
        {"type": "Polygon", "coordinates": [[[0, float("inf")], [1, 1], [2, 0]]]},
        {"type": "Polygon", "coordinates": [[[0, float("nan")], [1, 1], [2, 0]]]},
    ]
    for _ in range(60):
        rings = [shape(rng, rng.randrange(3, 40)) for _ in range(rng.randrange(1, 4))]
        shapes.append({"type": "Polygon", "coordinates": rings})
        shapes.append({"type": "MultiPolygon", "coordinates": [[r] for r in rings] + [rings]})
        shapes.append({"type": "GeometryCollection", "geometries": shapes[-2:]})
        shapes.append(json.dumps(shapes[-1]))
    for s in shapes:
        yield f"{str(s)[:60]}", lambda: area(s), lambda: port.area(s)


def benches():
    rng = random.Random(2)
    big = {"type": "Polygon", "coordinates": [shape(rng, 5000)]}
    many = {"type": "MultiPolygon", "coordinates": [[shape(rng, 30)] for _ in range(100)]}
    small = {"type": "Polygon", "coordinates": [shape(rng, 4)]}
    yield "Polygon with 5,000 points", lambda: area(big), lambda: port.area(big)
    yield "100 polygons with 30 points", lambda: area(many), lambda: port.area(many)
    yield "One square", lambda: area(small), lambda: port.area(small)
