import math
import random
import warnings

import mor_ffi
import numpy as np
from transforms3d import axangles, euler, quaternions

port = mor_ffi.load("transforms3d")
TOLERANCE = 1e-12
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "science",
    "purpose": "Converting rotations between angles, matrices and quaternions",
    "license": "BSD-2-Clause",
    "url": "https://github.com/matthew-brett/transforms3d",
    "covers": "`euler2mat`, `mat2euler`, `euler2quat`, `quat2euler`, `quat2mat`, `qmult`, `rotate_vector`, "
              "`axangle2mat`, `axangle2quat` and `quat2axangle`, for all 24 axis orders",
    "limits": "No `mat2quat` and `mat2axangle`, no affine matrices, zooms, shears or reflections. Axes only as a name. "
              "Results may differ in the last digits (1e-12).",
}


def _plain(v):
    return v.tolist() if isinstance(v, np.ndarray) else [_plain(e) for e in v] if isinstance(v, tuple) else float(v)


def cases():
    rng = random.Random(1)
    modules = {"euler2mat": euler, "mat2euler": euler, "euler2quat": euler, "quat2euler": euler, "quat2mat": quaternions,
               "qmult": quaternions, "rotate_vector": quaternions, "axangle2quat": quaternions,
               "quat2axangle": quaternions, "axangle2mat": axangles}

    def both(name, *args):
        return f"{name} {args}"[:90], lambda: _plain(getattr(modules[name], name)(*args)), \
            lambda: _plain(getattr(port, name)(*args))

    orders = [f + a + b + c for f in "sr" for a in "xyz" for b in "xyz" for c in "xyz" if a != b != c]
    for order in orders:
        for _ in range(3):
            a = [rng.uniform(-3.1, 3.1) for _ in range(3)]
            yield both("euler2mat", *a, order)
            yield both("euler2quat", *a, order)
            m = euler.euler2mat(*a, order)
            yield both("mat2euler", m, order)
            yield both("quat2euler", [rng.gauss(0, 1) for _ in range(4)], order)
        yield both("mat2euler", np.eye(3), order)
        yield both("mat2euler", euler.euler2mat(0.4, 0.0, 0.0, order), order)
    for _ in range(40):
        p, q = [rng.gauss(0, 1) for _ in range(4)], np.array([rng.gauss(0, 1) for _ in range(4)])
        v = [rng.gauss(0, 1) for _ in range(3)]
        yield both("quat2mat", q)
        yield both("qmult", p, q)
        yield both("rotate_vector", v, q, False)
        yield both("rotate_vector", v, q)
        yield both("axangle2mat", v, p[0] * 3)
        yield both("axangle2mat", v, p[0], True)
        yield both("axangle2quat", v, p[0] * 3)
        yield both("axangle2quat", v, p[0], True)
        yield both("quat2axangle", q)
    for q in ([1.0, 0, 0, 0], [0.0, 0, 0, 0], [-1.0, 0, 0, 0], [1.0, 1e-17, 0, 0], [1e-9, 0, 0, 0],
              [float("nan"), 0, 0, 1], [float("inf"), 0, 0, 1], [0.0, 1, 0, 0], [1.0, 2], [1.0, 2, 3, 4, 5]):
        yield both("quat2mat", np.array(q))
        yield both("quat2axangle", np.array(q))
        yield both("quat2euler", np.array(q))
    yield both("quat2axangle", np.array([1.0, 1e-4, 0, 0]), 0.01)
    for order in ("SXYZ", "xyz", "sxxy", "txyz", "", "sxyzz", "rXyZ"):
        yield both("euler2mat", 1.0, 2.0, 3.0, order)
        yield both("euler2quat", 1.0, 2.0, 3.0, order)
        yield both("mat2euler", np.eye(3), order)
    yield both("euler2mat", 1.0, 2.0, 3.0, (0, 0, 0, 0))
    yield both("mat2euler", np.eye(4))
    yield both("mat2euler", np.eye(2))
    yield both("mat2euler", [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    yield both("axangle2mat", [0.0, 0, 0], 1.0)
    yield both("axangle2quat", [0.0, 0, 0], 1.0)
    yield both("axangle2mat", [1.0, 0], 1.0)
    yield both("euler2mat", "a", 0.0, 0.0)


def benches():
    rng = random.Random(2)
    angles = [[rng.uniform(-math.pi, math.pi) for _ in range(3)] for _ in range(300)]
    quats = [np.array([rng.gauss(0, 1) for _ in range(4)]) for _ in range(300)]
    vector = [1.0, 2.0, 3.0]
    yield "300 angles to matrices, one by one", lambda: [euler.euler2mat(*a).tolist() for a in angles], \
        lambda: [port.euler2mat(*a).tolist() for a in angles]
    yield "300 quaternions to angles", lambda: [euler.quat2euler(q) for q in quats], \
        lambda: [port.quat2euler(q) for q in quats]
    yield "Rotate a vector by 300 quaternions", \
        lambda: [quaternions.rotate_vector(vector, q, False).tolist() for q in quats], \
        lambda: [port.rotate_vector(vector, q, False).tolist() for q in quats]
