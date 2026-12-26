import random

import haversine as original
import numpy
import mor_ffi

port = mor_ffi.load("haversine")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "geo",
    "purpose": "Distance between two places on the globe",
    "license": "MIT",
    "url": "https://github.com/mapado/haversine",
    "covers": "`haversine`, `haversine_vector` and `inverse_haversine`, in all units",
    "limits": "`haversine_vector` has no `normalize`, and `inverse_haversine_vector` is missing. The longitude that `inverse_haversine` gives for a start at a pole is rounding noise and can "
              "differ. Otherwise equal to the original within "
              "a relative difference of 1e-12. The original was measured without the optional Numba.",
}


def cases():
    rng = random.Random(1)
    units = ["km", "m", "mi", "nmi", "ft", "in", "rad", "deg"]
    points = [((0, 0), (0, 0)), ((0, 0), (0, 180)), ((90, 0), (-90, 0)), ((90.1, 0), (0, 0)), ((0, 0), (0, -180.5)),
              ((float("nan"), 0), (0, 0)), ((float("inf"), 0), (0, 0)), ((1, 2, 3), (4, 5)), ((-400.5, 999), (270, -540))]
    points += [((rng.uniform(-90, 90), rng.uniform(-180, 180)), (rng.uniform(-90, 90), rng.uniform(-180, 180)))
               for _ in range(100)]
    points += [((rng.uniform(-900, 900), rng.uniform(-900, 900)), (rng.uniform(-90, 90), 5)) for _ in range(40)]
    for a, b in points:
        u = rng.choice(units)
        for options in ({}, {"normalize": True}, {"check": False}):
            yield (f"{a} {b} {u} {options}", lambda: original.haversine(a, b, u, **options),
                   lambda: port.haversine(a, b, u, **options))
        d, way = rng.uniform(0, 9000), rng.uniform(-7, 7)
        # From a pole every direction is the same line, so the longitude is only rounding noise there.
        keep = 1 if abs(a[0]) == 90 else 2
        for normal in (False, True):
            yield (f"from {a} {d} {way}", lambda: original.inverse_haversine(a, d, way, normalize_output=normal)[:keep],
                   lambda: port.inverse_haversine(a, d, way, normalize_output=normal)[:keep])
    yield "bad unit", lambda: original.haversine((0, 0), (1, 1), "ly"), lambda: port.haversine((0, 0), (1, 1), "ly")
    for way in ("NORTHEAST", "WEST"):
        yield (way, lambda: original.inverse_haversine((10, 20), 5, original.Direction[way], "mi"),
               lambda: port.inverse_haversine((10, 20), 5, port.Direction[way], "mi"))
    grid = numpy.random.default_rng(1).uniform([-90, -180], [90, 180], (30, 2))
    for a, b, comb in ((grid, grid[::-1], False), (grid[:7], grid[7:], True), (grid[:7], grid[7:], False),
                       (grid * 2, grid, False), ((1, 2), (3, 4), False), ([(1, 2), (3, 4)], [(5, 6)], True)):
        yield (f"vector {len(a)} {len(b)} {comb}", lambda: original.haversine_vector(a, b, "m", comb).tolist(),
               lambda: port.haversine_vector(a, b, "m", comb).tolist())
    yield ("vector normalize", lambda: original.haversine_vector(grid, grid, normalize=True).tolist(),
           lambda: port.haversine_vector(grid, grid, normalize=True).tolist())


def benches():
    rng = numpy.random.default_rng(2)
    a, b = (rng.uniform([-90, -180], [90, 180], (1000, 2)) for _ in range(2))
    pairs = [(tuple(p), tuple(q)) for p, q in zip(a.tolist(), b.tolist())]
    yield ("1,000 distances, one call each", lambda: [original.haversine(p, q) for p, q in pairs],
           lambda: [port.haversine(p, q) for p, q in pairs])
    yield ("1,000 targets, one call each", lambda: [original.inverse_haversine(p, 5.0, 1.0) for p, _ in pairs],
           lambda: [port.inverse_haversine(p, 5.0, 1.0) for p, _ in pairs])
    yield ("Matrix of 1,000 by 1,000 with NumPy", lambda: original.haversine_vector(a, b, comb=True).tolist()[0],
           lambda: port.haversine_vector(a, b, comb=True).tolist()[0])
