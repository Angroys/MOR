import random

from vincenty import vincenty
import mor_ffi

port = mor_ffi.load("vincenty")
TOLERANCE = 2e-12

LIBRARY = {
    "topic": "geo",
    "purpose": "Exact distance between two places on the ellipsoid",
    "license": "Unlicense",
    "url": "https://github.com/maurycyp/vincenty",
    "covers": "`vincenty` in kilometers and miles, and a new `vincenty_many` for lists",
    "limits": "The result is rounded to the millimeter as in the original. It may differ in the last digit, by a relative "
              "difference of up to 2e-12.",
}


def cases():
    rng = random.Random(1)
    nan, inf = float("nan"), float("inf")
    pairs = [((0.0, 0.0), (0.0, 0.0)), ((0.0, 0.0), (0.0, 1.0)), ((0.0, 0.0), (1.0, 0.0)), ((0.0, 0.0), (0.5, 179.5)),
             ((0.0, 0.0), (0.5, 179.7)), ((90, 0), (-90, 0)), ((90, 10), (90, 20)), ((0, 0), (0, 180)), ((0, 0), (0, 360)),
             ((nan, 0), (0, 0)), ((inf, 0), (0, 0)), ((0, 0), (0, inf)), ((42.3541165, -71.0693514), (40.7791472, -73.9680804)),
             ((1,), (2, 3)), ((100, 200), (300, 400))]
    pairs += [((rng.uniform(-90, 90), rng.uniform(-180, 180)), (rng.uniform(-90, 90), rng.uniform(-180, 180)))
              for _ in range(150)]
    pairs += [((rng.uniform(-1, 1), 0), (rng.uniform(-1, 1), rng.uniform(179, 180))) for _ in range(40)]
    for a in list(pairs):
        if len(a[0]) == 2:
            (lat, lon), _ = a
            pairs.append((a[0], (lat + rng.uniform(-1e-4, 1e-4), lon + rng.uniform(-1e-4, 1e-4))))
    for a, b in pairs:
        for miles in (False, True):
            yield f"{a} {b} {miles}", lambda: vincenty(a, b, miles), lambda: port.vincenty(a, b, miles)
    left, right = [p[0] for p in pairs[20:80]], [p[1] for p in pairs[20:80]]
    yield "many", lambda: [vincenty(a, b) for a, b in zip(left, right)], lambda: port.vincenty_many(left, right)


def benches():
    rng = random.Random(2)
    a = [(rng.uniform(-80, 80), rng.uniform(-180, 180)) for _ in range(300)]
    b = [(rng.uniform(-80, 80), rng.uniform(-180, 180)) for _ in range(300)]
    yield ("300 distances, one call each", lambda: [vincenty(p, q) for p, q in zip(a, b)],
           lambda: [port.vincenty(p, q) for p, q in zip(a, b)])
    yield ("300 distances in one call (new function)", lambda: [vincenty(p, q) for p, q in zip(a, b)],
           lambda: port.vincenty_many(a, b))
    yield "The same point", lambda: vincenty(a[0], a[0]), lambda: port.vincenty(a[0], a[0])
