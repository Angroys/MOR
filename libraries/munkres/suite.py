import random
from fractions import Fraction

import mor_ffi
import munkres
import numpy as np

port = mor_ffi.load("munkres")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "The cheapest way to assign workers to jobs (Hungarian method)",
    "license": "Apache-2.0",
    "url": "https://pypi.org/project/munkres/",
    "covers": "`Munkres.compute`, `pad_matrix`, `make_cost_matrix`, `DISALLOWED` and `UnsolvableMatrix`",
    "limits": "Costs must be `int` or `float`. Integers near 2**53, `Decimal` and `Fraction` are refused. None of the many "
              "extra solvers of version 3. The original solves matrices with 16 or more cells in C. The port "
              "follows both of its methods, so it also picks the same one of several equally good assignments.",
    "compiled": True,
}


def solve(module, m, forbid=()):
    m = [[module.DISALLOWED if (i, j) in forbid else v for j, v in enumerate(row)] for i, row in enumerate(m)]
    try:
        return module.Munkres().compute(m)
    except module.UnsolvableMatrix as e:
        return "unsolvable", str(e), e.rows, e.cols


def cases():
    rng = random.Random(1)
    for i in range(400):
        n, m = rng.randrange(1, 13), rng.randrange(1, 13)
        high = rng.choice([2, 4, 10, 1000])
        draw = [lambda: rng.randrange(high), lambda: rng.uniform(-high, high), lambda: rng.randrange(high) / 4][i % 3]
        matrix = [[draw() for _ in range(m)] for _ in range(n)]
        share = rng.choice([0, 0, 0.2, 0.6])
        gone = {(a, b) for a in range(n) for b in range(m) if rng.random() < share}
        yield f"{n} x {m}, {i}", lambda: solve(munkres, matrix, gone), lambda: solve(port, matrix, gone)
        yield f"profit {i}", lambda: munkres.make_cost_matrix(matrix), lambda: port.make_cost_matrix(matrix)
    big = [[rng.random() for _ in range(60)] for _ in range(60)]
    yield "60 x 60", lambda: solve(munkres, big), lambda: solve(port, big)
    inf, nan = float("inf"), float("nan")
    for matrix in [[], [[]], [[], []], [[5]], [[1, 2], [3]], [[nan, 1], [1, 1]], [[-inf, 1], [1, 1]], [[inf, 1], [1, inf]],
                   [[inf]], [["a"]], ["ab"], 5, [[None]], [[1, True]], [[1e308, 1], [1, 1]], [[10 ** 30, 1], [1, 2]],
                   [[Fraction(1, 2)]], [[1, 2.5], [2, 3]]]:
        yield f"{matrix}", lambda: solve_plain(munkres, matrix), lambda: solve_plain(port, matrix)
    for a in [np.arange(20).reshape(4, 5), np.array(big)[:9, :6]]:
        yield f"numpy {a.shape}", lambda: solve_plain(munkres, a), lambda: solve_plain(port, a)
    for a in [[[1, 2, 3]], [[1], [2]], [[1, 2], [3]], []]:
        yield f"pad {a}", lambda: munkres.Munkres().pad_matrix(a), lambda: port.Munkres().pad_matrix(a)


def solve_plain(module, m):
    return module.Munkres().compute(m)


def benches():
    rng = random.Random(2)
    typical = [[rng.randrange(1000) for _ in range(50)] for _ in range(50)]
    large = [[rng.random() for _ in range(200)] for _ in range(200)]
    small = [[5, 9, 1], [10, 3, 2], [8, 7, 4]]
    a, b = munkres.Munkres(), port.Munkres()
    yield "50 x 50 integers", lambda: a.compute(typical), lambda: b.compute(typical)
    yield "200 x 200 floats", lambda: a.compute(large), lambda: b.compute(large)
    yield "3 x 3 integers", lambda: a.compute(small), lambda: b.compute(small)
