import random

import mor_ffi
import numpy as np
import pyquaternion

port = mor_ffi.load("pyquaternion")
O, P = pyquaternion.Quaternion, port.Quaternion
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "science",
    "purpose": "Rotations in space with quaternions",
    "license": "MIT",
    "url": "https://github.com/KieranWynn/pyquaternion",
    "covers": "The class `Quaternion`: arithmetic, powers, `rotate`, `slerp`, `exp`, `log`, matrices, axis, angle and "
              "yaw, pitch and roll",
    "limits": "No `derivative`, `integrate`, `random`, `exp_map`, `log_map` or `sym_distance`. `q` and `elements` are "
              "copies, so changing them does not change the quaternion. Results may differ in the last digits (1e-12). "
              "The original builds small NumPy arrays for each step, which is slow for four numbers.",
}


def _plain(v):
    if isinstance(v, (O, P)):
        return [float(e) for e in v.elements]
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, (tuple, list)):
        return [_plain(e) for e in v]
    return bool(v) if isinstance(v, np.bool_) else float(v) if isinstance(v, float) else v


def both(label, f):
    return label, lambda: _plain(f(O)), lambda: _plain(f(P))


def cases():
    rng = random.Random(1)

    def four(k):
        q = [rng.gauss(0, 1) for _ in range(4)]
        if k % 3 == 0:
            n = sum(e * e for e in q) ** 0.5
            q = [e / n for e in q]
        return [0.0, 1.0, 0.0, 0.0] if k == 7 else [round(e) + 0.0 for e in q] if k % 5 == 0 else q

    for k in range(45):
        a, b, v, t = four(k), four(k + 1), [rng.gauss(0, 3) for _ in range(3)], rng.uniform(-0.2, 1.2)
        for name, f in {
            "multiply": lambda Q: Q(a) * Q(b), "divide": lambda Q: Q(a) / Q(b), "add": lambda Q: Q(*a) + Q(b) - 2,
            "scale": lambda Q: 2 * Q(a) * 0.5 / 3, "power": lambda Q: Q(a) ** t, "square": lambda Q: Q(a) ** 2,
            "inverse": lambda Q: Q(a).inverse, "unit": lambda Q: [Q(a).unit, Q(a).norm, Q(a).is_unit()],
            "rotate": lambda Q: Q(a).rotate(v), "rotate tuple": lambda Q: Q(a).rotate(tuple(v)),
            "rotate array": lambda Q: Q(a).rotate(np.array(v)), "rotate quaternion": lambda Q: Q(a).rotate(Q(b)),
            "slerp": lambda Q: Q.slerp(Q(a), Q(b), t), "slerp near": lambda Q: Q.slerp(Q(a), Q(a) + 1e-3, t),
            "between": lambda Q: list(Q.intermediates(Q(a), Q(b), 3, True)),
            "exp": lambda Q: Q.exp(Q(a)), "log": lambda Q: Q.log(Q(a)),
            "distance": lambda Q: Q.absolute_distance(Q(a), Q(b)),
            "matrix": lambda Q: Q(a).rotation_matrix, "matrix 4": lambda Q: Q(a).transformation_matrix,
            "from matrix": lambda Q: Q(matrix=O(a).rotation_matrix), "angles": lambda Q: Q(a).yaw_pitch_roll,
            "axis": lambda Q: [Q(a).axis, Q(a).angle, Q(a).degrees], "from axis": lambda Q: Q(axis=v, angle=t * 9),
            "degrees": lambda Q: Q(axis=v, degrees=t * 400), "equal": lambda Q: [Q(a) == Q(b), Q(a) == Q(a) + 1e-15],
            "text": lambda Q: [str(Q(a)), hash(Q(a)), bool(Q(a)), float(Q(a)), Q(a)[2]], "dot": lambda Q: Q(a) @ Q(b),
        }.items():
            yield both(f"{name} {k}", f)

    def changed(Q):
        a, b = Q(1, 2, 3, 4), Q(-4, 3, 1, 1)
        Q.slerp(a, b)
        c = Q(2, 0, 0, 2)
        c.rotate([1, 0, 0])
        return [a, b, c]

    yield both("normalises in place", changed)
    zero = [0, 0, 0, 0]
    for label, f in {
        "zero inverse": lambda Q: Q(zero).inverse, "zero divide": lambda Q: Q(1) / Q(zero),
        "zero unit": lambda Q: Q(zero).unit, "zero log": lambda Q: Q.log(Q(zero)), "zero power": lambda Q: Q(zero) ** 2,
        "zero axis": lambda Q: Q(axis=[0, 0, 0], angle=1), "zero rotate": lambda Q: Q(zero).rotate([1, 2, 3]),
        "real power": lambda Q: Q(4) ** 0.5, "real negative": lambda Q: Q(-4) ** 3,
        "three numbers": lambda Q: Q(1, 2, 3), "five numbers": lambda Q: Q([1, 2, 3, 4, 5]), "none": lambda Q: Q(None),
        "words": lambda Q: Q("a", 1, 2, 3), "text number": lambda Q: Q("1.5"), "empty": lambda Q: Q(),
        "empty list": lambda Q: Q([]), "scalar": lambda Q: Q(scalar=2, vector=[1, 2, 3]),
        "scalar only": lambda Q: Q(scalar=2), "real": lambda Q: Q(real=1, imaginary=(4, 5, 6)),
        "no axis": lambda Q: Q(angle=2), "array": lambda Q: Q(array=np.arange(4.0)),
        "short array": lambda Q: Q(array=[1, 2]), "mirror": lambda Q: Q(matrix=np.diag([1.0, 1, -1])),
        "stretched": lambda Q: Q(matrix=np.eye(3) * 2), "matrix 4x4": lambda Q: Q(matrix=np.eye(4)),
        "matrix 2x2": lambda Q: Q(matrix=np.eye(2)), "matrix list": lambda Q: Q(matrix=[[1]]),
        "half turns": lambda Q: [Q(matrix=np.diag(d)) for d in ([1.0, -1, -1], [-1.0, 1, -1], [-1.0, -1, 1])],
        "identity axis": lambda Q: Q().axis, "vector size": lambda Q: Q().rotate([1, 2]),
        "vector empty": lambda Q: Q().rotate([]),
    }.items():
        yield both(label, f)


def benches():
    rng = random.Random(2)
    vectors = [[rng.gauss(0, 1) for _ in range(3)] for _ in range(300)]
    a, b = O(axis=[1, 2, 3], angle=1.0), O(axis=[3, 2, 1], angle=2.0)
    c, d = P(axis=[1, 2, 3], angle=1.0), P(axis=[3, 2, 1], angle=2.0)
    yield "Rotate 300 vectors one by one", lambda: [a.rotate(v) for v in vectors], lambda: [c.rotate(v) for v in vectors]
    yield "100 steps between two rotations", lambda: [_plain(q) for q in O.intermediates(a, b, 100)], \
        lambda: [_plain(q) for q in P.intermediates(c, d, 100)]
    yield "One multiplication", lambda: _plain(a * b), lambda: _plain(c * d)
