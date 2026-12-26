import random

import fastdtw
import mor_ffi
import numpy as np

port = mor_ffi.load("fastdtw")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "science",
    "purpose": "Aligning two time series of different speed",
    "license": "MIT",
    "url": "https://github.com/slaypni/fastdtw",
    "covers": "`fastdtw` and `dtw` for series of numbers or points, with any p-norm as distance",
    "limits": "No distance functions written in Python. The original is its pure Python version, which pip installs when "
              "its C++ part is not built. The port keeps the search window as ranges and not as a set of cells, which "
              "explains part of the gain. Distances may differ in the last digits (1e-12).",
}


def _pair(rng, n, m):
    return [rng.gauss(0, 3) for _ in range(n)], [rng.gauss(0, 3) for _ in range(m)]


def cases():
    rng = random.Random(1)
    yield "docs", lambda: fastdtw.fastdtw([1, 2, 3, 4, 5], [2, 3, 4]), lambda: port.fastdtw([1, 2, 3, 4, 5], [2, 3, 4])
    for n, m in [(0, 0), (0, 3), (3, 0), (1, 1), (1, 9), (9, 1), (2, 2), (3, 3), (4, 3), (64, 64), (65, 63)]:
        x, y = _pair(rng, n, m)
        yield f"fastdtw {n} {m}", lambda: fastdtw.fastdtw(x, y), lambda: port.fastdtw(x, y)
        yield f"dtw {n} {m}", lambda: fastdtw.dtw(x, y), lambda: port.dtw(x, y)
    for k in range(120):
        x, y = _pair(rng, rng.randrange(1, 90), rng.randrange(1, 90))
        if k % 3 == 0:  # whole numbers give many ties
            x, y = [float(round(v)) for v in x], [float(round(v)) for v in y]
        radius = rng.choice([0, 1, 1, 2, 5, 30])
        yield f"random {k} radius {radius}", lambda: fastdtw.fastdtw(x, y, radius), lambda: port.fastdtw(x, y, radius)
    for k in range(40):
        dim = rng.randrange(1, 5)
        x = np.array([[rng.gauss(0, 2) for _ in range(dim)] for _ in range(rng.randrange(1, 40))])
        y = np.array([[rng.gauss(0, 2) for _ in range(dim)] for _ in range(rng.randrange(1, 40))])
        dist = rng.choice([None, 1, 2, 3, 2.5, float("inf")])
        yield f"points {k} {dist}", lambda: fastdtw.fastdtw(x, y, 1, dist), lambda: port.fastdtw(x, y, 1, dist)
        yield f"points exact {k}", lambda: fastdtw.dtw(x, y, dist), lambda: port.dtw(x, y, dist)
    a, b = [1.0, float("nan"), 2.0, 5.0], [1.0, 2.0, float("inf"), 5.0]
    yield "nan and inf", lambda: fastdtw.dtw(a, b), lambda: port.dtw(a, b)
    yield "bad dist", lambda: fastdtw.fastdtw([1], [2], 1, -1), lambda: port.fastdtw([1], [2], 1, -1)
    p, q = np.zeros((3, 2)), np.zeros((3, 3))
    yield "bad shape", lambda: fastdtw.fastdtw(p, q), lambda: port.fastdtw(p, q)
    yield "text", lambda: fastdtw.fastdtw(["a"], ["b"]), lambda: port.fastdtw(["a"], ["b"])
    yield "function", lambda: fastdtw.dtw(p, p, max), lambda: port.dtw(p, p, max)


def benches():
    rng = random.Random(2)
    x, y = _pair(rng, 1000, 1000)
    u, v = _pair(rng, 120, 120)
    s, t = _pair(rng, 3, 3)
    yield "Align two series of 1,000 values", lambda: fastdtw.fastdtw(x, y), lambda: port.fastdtw(x, y)
    yield "Exact alignment of 120 values", lambda: fastdtw.dtw(u, v), lambda: port.dtw(u, v)
    yield "Align two series of 3 values", lambda: fastdtw.fastdtw(s, t), lambda: port.fastdtw(s, t)
