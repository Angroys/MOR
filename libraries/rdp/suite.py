import random

import numpy
from rdp import rdp
import mor_ffi

port = mor_ffi.load("rdp")

LIBRARY = {
    "topic": "geo",
    "purpose": "Fewer points for a line that looks the same",
    "license": "MIT",
    "url": "https://github.com/fhirschmann/rdp",
    "covers": "`rdp` with `epsilon`, `algo` and `return_mask`, for lists and NumPy arrays with 2 or 3 numbers per point",
    "limits": "No custom distance function and no negative epsilon. With `algo=\"rec\"` it runs the same loop, not a recursion. "
              "The original calls NumPy several times for each point, which explains the large gain.",
}


def walk(rng, n, dim, whole=False):
    p, points = [0] * dim, []
    for _ in range(n):
        p = [x + (rng.randrange(-3, 4) if whole else rng.gauss(0, 1)) for x in p]
        points.append(p)
    return points


def result(f, *a, **k):
    r = f(*a, **k)
    return r.tolist() if hasattr(r, "tolist") else r


def cases():
    rng = random.Random(1)
    lines = [[], [[1, 2]], [[1, 2], [3, 4]], [[1, 1], [2, 2], [3, 3], [4, 4]], [(0, 0), (5, 5.5), (10, 0)], [[0, 0], [3, 4], [0, 0]],
             [[1, 2], [3]], [[1], [2], [3]], [[1, 2, 3, 4]] * 4, [[float("nan"), 1], [2, 3], [4, 5]], [[0, 0]] * 5]
    for _ in range(25):
        n = rng.randrange(3, 60)
        lines += [walk(rng, n, 2), walk(rng, n, 3), walk(rng, n, 2, True), walk(rng, n, 3, True)]
    for line in lines:
        eps = rng.choice([0, 0.1, 0.5, 1, 2.5])
        for options in ({}, {"algo": "rec"}, {"return_mask": True}, {"algo": "rec", "return_mask": True}):
            yield (f"{str(line)[:40]} {eps} {options}", lambda: result(rdp, line, eps, **options),
                   lambda: result(port.rdp, line, eps, **options))
        if len(line) > 11:
            a = numpy.array(line)
            yield f"array {eps}", lambda: result(rdp, a, eps), lambda: result(port.rdp, a, eps)
            yield f"part of an array {eps}", lambda: result(rdp, a[::2], eps), lambda: result(port.rdp, a[::2], eps)
    yield "algo", lambda: rdp(lines[3], algo="x"), lambda: port.rdp(lines[3], algo="x")


def benches():
    rng = random.Random(2)
    line, small = walk(rng, 1000, 2), walk(rng, 5, 2)
    a = numpy.array(line)
    yield "1,000 points in a list, epsilon 1", lambda: rdp(line, 1.0), lambda: port.rdp(line, 1.0)
    yield "1,000 points in a NumPy array", lambda: rdp(a, 1.0).tolist(), lambda: port.rdp(a, 1.0).tolist()
    yield "5 points", lambda: rdp(small, 0.5), lambda: port.rdp(small, 0.5)
