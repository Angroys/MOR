import random

import jenkspy
import mor_ffi
import numpy as np

port = mor_ffi.load("jenkspy")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Natural breaks, for example to colour a map",
    "license": "MIT",
    "url": "https://github.com/mthh/jenkspy",
    "covers": "`jenks_breaks`",
    "limits": "No `JenksNaturalBreaks` class. Returns Python numbers instead of NumPy ones. The original is written in C.",
    "compiled": True,
}


def original(values, n):
    return [v.item() for v in jenkspy.jenks_breaks(values, n)]


def cases():
    rng = random.Random(1)
    for i in range(150):
        n = rng.randrange(1, 120)
        values = [[rng.uniform(-50, 50), rng.randrange(-20, 20), round(rng.gauss(0, 3), 1)][i % 3] for _ in range(n)]
        k = rng.randrange(1, 9)
        yield f"{n} values, {k} classes, {i}", lambda: original(values, k), lambda: port.jenks_breaks(values, k)
    data = [rng.gauss(0, 1) for _ in range(50)]
    for values in [np.array(data), np.arange(30), np.array(data, dtype="float32"), tuple(data), [1, 2.5, 3], [7] * 5]:
        yield f"{type(values)}", lambda: original(values, 3), lambda: port.jenks_breaks(values, 3)
    for values, k in [([], 1), ([1, 2], 3), ([1, 1, 2], 3), ([1, 2, 3], 0), ([1, 2, 3], -1), ([1, 2, 3], 1.5),
                      ([1, 2, 3], 2.0), ("123", 2), (5, 1), ([1, float("nan")], 1), ([1, float("inf")], 1),
                      ([[1, 2], [3, 4]], 2), (np.zeros((2, 2)), 1), ([1, None], 1), ([1, "a"], 1), ([1, 2, 3], "2")]:
        yield f"{values!r} {k!r}", lambda: original(values, k), lambda: port.jenks_breaks(values, k)


def benches():
    rng = random.Random(2)
    data = [rng.gauss(100, 25) for _ in range(1000)]
    small = data[:20]
    yield "1,000 values, 6 classes", lambda: jenkspy.jenks_breaks(data, 6), lambda: port.jenks_breaks(data, 6)
    yield "1,000 values, 20 classes", lambda: jenkspy.jenks_breaks(data, 20), lambda: port.jenks_breaks(data, 20)
    yield "20 values, 4 classes", lambda: jenkspy.jenks_breaks(small, 4), lambda: port.jenks_breaks(small, 4)
