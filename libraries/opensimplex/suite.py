import random

import numpy as np
import opensimplex

import mor_ffi

port = mor_ffi.load("opensimplex")

LIBRARY = {
    "topic": "graphics",
    "purpose": "Smooth noise for terrain and textures",
    "license": "MIT",
    "url": "https://github.com/lmas/opensimplex",
    "covers": "All functions and the class `OpenSimplex`, in 2, 3 and 4 dimensions",
    "limits": "Coordinates must be below 1e15, and arrays must have one dimension and 64-bit floats. **The original was "
              "timed without Numba.** With the optional Numba package it compiles the same functions and is much faster "
              "than shown here.",
}


def cases():
    rng = random.Random(1)
    seeds = [0, 3, 1234, -5, 2**63 - 1, -2**63, 2**70 + 11, rng.getrandbits(64)]
    for seed in seeds:
        a, b = opensimplex.OpenSimplex(seed), port.OpenSimplex(seed)
        yield f"seed {seed}", a.get_seed, b.get_seed
        for n in (2, 3, 4):
            points = [[rng.uniform(-50, 50) for _ in range(n)] for _ in range(300)]
            points += [[rng.randrange(-4, 5) / 2 for _ in range(n)] for _ in range(100)]
            points += [[rng.uniform(-1e9, 1e9) for _ in range(n)] for _ in range(20)]
            for k in range(0, len(points), 20):
                part = points[k:k + 20]
                yield (f"noise{n} seed {seed} #{k}", lambda: [getattr(a, f"noise{n}")(*p) for p in part],
                       lambda: [getattr(b, f"noise{n}")(*p) for p in part])
            axes = [np.array([rng.uniform(-9, 9) for _ in range(rng.randrange(1, 6))]) for _ in range(n)]
            yield (f"noise{n}array seed {seed}", lambda: getattr(a, f"noise{n}array")(*axes).tolist(),
                   lambda: getattr(b, f"noise{n}array")(*axes).tolist())
    for n in (2, 3, 4):
        for bad in (float("nan"), float("inf"), "x", None):
            p = [0.5] * (n - 1) + [bad]
            yield (f"noise{n} {bad}", lambda: getattr(opensimplex, f"noise{n}")(*p),
                   lambda: getattr(port, f"noise{n}")(*p))
        yield f"noise{n} whole", lambda: getattr(opensimplex, f"noise{n}")(*[1] * n), lambda: getattr(port, f"noise{n}")(*[1] * n)
    empty, x = np.empty(0), np.array([0.5, 1.5])
    yield "empty", lambda: opensimplex.noise2array(x, empty).tolist(), lambda: port.noise2array(x, empty).tolist()
    yield "lists", lambda: opensimplex.noise2array([1.0], [2.0]), lambda: port.noise2array([1.0], [2.0])

    def module(m):
        m.seed(77)
        out = m.get_seed(), m.noise2(0.1, 0.2)
        m.seed()
        return out, m.get_seed(), m.noise2(0.1, 0.2)
    yield "module seed", lambda: module(opensimplex), lambda: module(port)
    yield "seed is text", lambda: opensimplex.OpenSimplex("a"), lambda: port.OpenSimplex("a")


def benches():
    rng = random.Random(2)
    a, b = opensimplex.OpenSimplex(5), port.OpenSimplex(5)
    p2 = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(500)]
    p4 = [tuple(rng.uniform(-50, 50) for _ in range(4)) for _ in range(300)]
    x = np.linspace(0, 6, 64)
    yield "500 points in 2D, one call each", lambda: [a.noise2(*p) for p in p2], lambda: [b.noise2(*p) for p in p2]
    yield ("A 64 x 64 texture with noise2array", lambda: a.noise2array(x, x).tolist(),
           lambda: b.noise2array(x, x).tolist())
    yield "300 points in 4D, one call each", lambda: [a.noise4(*p) for p in p4], lambda: [b.noise4(*p) for p in p4]
    yield "Prepare a seed", lambda: opensimplex.OpenSimplex(9).get_seed(), lambda: port.OpenSimplex(9).get_seed()
