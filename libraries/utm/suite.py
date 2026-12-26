import random

import numpy
import utm
import mor_ffi

port = mor_ffi.load("utm")
TOLERANCE = 1e-11

LIBRARY = {
    "topic": "geo",
    "purpose": "UTM map coordinates from latitude and longitude, and back",
    "license": "MIT",
    "url": "https://github.com/Turbo87/utm",
    "covers": "`from_latlon` and `to_latlon` for numbers and NumPy arrays, with all options",
    "limits": "Zone numbers must be `int`. `to_latlon` refuses places within about one degree of a pole, where UTM is not "
              "defined and the original gives meaningless numbers. Equal to the original within a relative difference of 1e-11. The original uses NumPy "
              "even for one number, which explains much of the gain in single calls.",
}


def lists(result):
    return [x.tolist() if hasattr(x, "tolist") else x for x in result]


def cases():
    rng = random.Random(1)
    nan = float("nan")
    points = [(0, 0), (84, 180), (-80, -180), (84.01, 0), (-80.01, 0), (0, 180.01), (nan, 0), (0, nan), (60, 4), (75, 10),
              (80, 20.9), (75, 33), (75, 42), (56, 3), (63.99, 11.99), (-0.0, 0), (-1e-9, 5)]
    points += [(rng.uniform(-80, 84), rng.uniform(-180, 180)) for _ in range(120)]
    options = [{}, {"force_zone_number": 0}, {"force_zone_number": 61}, {"force_zone_letter": "N"}, {"force_zone_letter": "c"},
               {"force_zone_number": 5, "force_zone_letter": "I"}, {"force_northern": True}, {"force_northern": False},
               {"force_zone_letter": "N", "force_northern": True}, {"force_zone_letter": "A"}]
    for a, b in points:
        yield f"from {a} {b}", lambda: utm.from_latlon(a, b), lambda: port.from_latlon(a, b)
        o = rng.choice(options)
        yield f"from {a} {b} {o}", lambda: utm.from_latlon(a, b, **o), lambda: port.from_latlon(a, b, **o)
        near = {"force_zone_number": min(60, int((b if b == b else 0) + 180) // 6 + 1)}
        yield f"from {a} {b} {near}", lambda: utm.from_latlon(a, b, **near), lambda: port.from_latlon(a, b, **near)
    for _ in range(150):
        e, n, z = rng.uniform(1e5, 1e6), rng.uniform(0, 1e7), rng.randrange(1, 61)
        letter = rng.choice("CDEFGHJKLMNPQRSTUVWX")
        yield f"to {e} {n} {z}{letter}", lambda: utm.to_latlon(e, n, z, letter), lambda: port.to_latlon(e, n, z, letter)
        yield (f"to {e} {n} {z}", lambda: utm.to_latlon(e, n, z, northern=e > 5e5),
               lambda: port.to_latlon(e, n, z, northern=e > 5e5))
    for args in ((99999, 0, 1, "N"), (1000000, 0, 1, "N"), (500000, -1, 1, "N"), (500000, 10000001, 1, "N"),
                 (500000, 0, 0, "N"), (500000, 0, 61, "N"), (500000, 0, 1, "I"), (500000, 0, 1, "Y"), (500000, 0, 1),
                 (500000, 0, 1, "N", True), (50000, 0, 1, "N", None, False), (500000, 0, 1, ""), (nan, 0, 1, "N")):
        yield f"to {args}", lambda: utm.to_latlon(*args), lambda: port.to_latlon(*args)
    grid = numpy.random.default_rng(1)
    lat, lon = grid.uniform(40, 47, (4, 9)), grid.uniform(6.1, 11.9, (4, 9))
    for a, b, o in ((lat, lon, {}), (lat, 7.5, {}), (-lat, lon, {}), (lat - 43, lon, {}), (lat - 43, lon, {"force_northern": True}),
                    (lat * 2, lon, {}), (lat, lon, {"force_zone_number": 31})):
        yield f"array {o}", lambda: lists(utm.from_latlon(a, b, **o)), lambda: lists(port.from_latlon(a, b, **o))
    e, n = grid.uniform(2e5, 8e5, 50), grid.uniform(1e6, 8e6, 50)
    yield "array back", lambda: lists(utm.to_latlon(e, n, 33, "U")), lambda: lists(port.to_latlon(e, n, 33, "U"))
    yield "array out", lambda: lists(utm.to_latlon(e * 2, n, 33, "U")), lambda: lists(port.to_latlon(e * 2, n, 33, "U"))


def benches():
    rng = random.Random(2)
    points = [(rng.uniform(-80, 84), rng.uniform(-180, 180)) for _ in range(500)]
    back = [utm.from_latlon(*p) for p in points]
    grid = numpy.random.default_rng(2)
    lat, lon = grid.uniform(40, 47, 100000), grid.uniform(6.1, 11.9, 100000)
    yield ("500 places to UTM, one call each", lambda: [utm.from_latlon(*p) for p in points],
           lambda: [port.from_latlon(*p) for p in points])
    yield ("500 places from UTM, one call each", lambda: [utm.to_latlon(*p) for p in back],
           lambda: [port.to_latlon(*p) for p in back])
    yield ("100,000 places in one NumPy array", lambda: utm.from_latlon(lat, lon)[2:],
           lambda: port.from_latlon(lat, lon)[2:])
