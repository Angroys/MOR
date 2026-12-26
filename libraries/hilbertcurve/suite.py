import random

import mor_ffi
from hilbertcurve.hilbertcurve import HilbertCurve

port = mor_ffi.load("hilbertcurve")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Positions along a Hilbert curve, in any number of dimensions",
    "license": "MIT",
    "url": "https://github.com/galtay/hilbertcurve",
    "covers": "`HilbertCurve` with all four conversions between distances and points",
    "limits": "Curves with p * n up to 64 bits, `n_procs=0`, and lists or tuples but no NumPy arrays. "
              "The single conversions refuse values outside the curve, where the original returns a meaningless number.",
}


def cases():
    rng = random.Random(1)
    for _ in range(60):
        n = rng.randrange(1, 9)
        p = rng.randrange(1, 64 // n + 1)
        a, b = HilbertCurve(p, n), port.HilbertCurve(p, n)
        hs = [0, a.max_h] + [rng.randrange(a.max_h + 1) for _ in range(20)]
        ps = [tuple(rng.randrange(a.max_x + 1) for _ in range(n)) for _ in range(20)]
        yield f"points p={p} n={n}", lambda: a.points_from_distances(hs), lambda: b.points_from_distances(hs)
        yield f"distances p={p} n={n}", lambda: a.distances_from_points(ps), lambda: b.distances_from_points(ps)
        yield f"one point p={p} n={n}", lambda: a.point_from_distance(hs[2]), lambda: b.point_from_distance(hs[2])
        yield f"one distance p={p} n={n}", lambda: a.distance_from_point(ps[0]), lambda: b.distance_from_point(ps[0])
        yield f"tuples p={p} n={n}", lambda: a.points_from_distances(tuple(hs), match_type=True), \
            lambda: b.points_from_distances(tuple(hs), match_type=True)
    for args in [(0, 2), (2, 0), (1.5, 2), (2, 1.5), (3.0, 2.0), (2, 2, -2), (2, 2, 0.5), (-1, 2)]:
        yield f"curve {args}", lambda: str(HilbertCurve(*args)), lambda: str(port.HilbertCurve(*args))
    a, b = HilbertCurve(3, 2), port.HilbertCurve(3, 2)
    for hs in [[], [64], [-1], [1.5], [3.0], (1, 2)]:
        yield f"distances {hs}", lambda: a.points_from_distances(hs), lambda: b.points_from_distances(hs)
    for ps in [[], [[8, 0]], [[0, -1]], [[1]], [[1.0, 2.0]], [[0.5, 1]], [[1, 2, 3]], ([1, 2],)]:
        yield f"points {ps}", lambda: a.distances_from_points(ps), lambda: b.distances_from_points(ps)
    for args in [(13, 5), (100, 2)]:
        yield f"large curve {args}", lambda: str(HilbertCurve(*args)), lambda: str(port.HilbertCurve(*args))


def benches():
    rng = random.Random(2)
    a, b = HilbertCurve(16, 2), port.HilbertCurve(16, 2)
    c, d = HilbertCurve(10, 3), port.HilbertCurve(10, 3)
    ps = [[rng.randrange(65536), rng.randrange(65536)] for _ in range(1000)]
    hs = [rng.randrange(2 ** 30) for _ in range(1000)]
    yield ("Distances of 1,000 points in two dimensions", lambda: a.distances_from_points(ps),
           lambda: b.distances_from_points(ps))
    yield ("1,000 distances to points in three dimensions", lambda: c.points_from_distances(hs),
           lambda: d.points_from_distances(hs))
    yield ("Distances of 1,000 points, one call each", lambda: [a.distance_from_point(p) for p in ps],
           lambda: [b.distance_from_point(p) for p in ps])
