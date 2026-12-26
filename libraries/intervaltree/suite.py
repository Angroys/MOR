import random

import intervaltree
import mor_ffi

port = mor_ffi.load("intervaltree")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Finding the intervals at a point or in a range",
    "license": "Apache-2.0",
    "url": "https://github.com/chaimleib/intervaltree",
    "covers": "building an `IntervalTree` and the queries `at`, `overlap`, `envelop`, `overlaps` and `tree[...]`",
    "limits": "The tree is built once: no `add`, `remove`, `chop`, `split` or `merge`. Bounds must be `int` or `float`, "
              "so dates have to be turned into numbers. Uses a simpler tree than the original. An instance must not be "
              "used by two threads at once.",
}


def plain(found):
    return {tuple(iv) for iv in found}


def cases():
    rng = random.Random(1)
    for i in range(60):
        n = rng.randrange(0, 70)
        draw = (lambda: rng.uniform(-50, 50)) if i % 2 else (lambda: rng.randrange(20))
        rows = [(b, b + abs(draw()) / rng.choice([1, 4]) + 1, rng.choice([None, "x", j])) for j, b in
                enumerate(draw() for _ in range(n))]
        a, b = intervaltree.IntervalTree.from_tuples(rows), port.IntervalTree.from_tuples(rows)
        yield f"size {i}", lambda: (len(a), a.begin(), a.end(), plain(a)), lambda: (len(b), b.begin(), b.end(), plain(b))
        for _ in range(4):
            p, q = draw(), draw()
            hit = rng.choice(rows)[0] if rows else p
            end = rng.choice(rows)[1] if rows else p
            for f in ("at", "overlaps"):
                for v in (p, hit, end):
                    yield f"{f} {v} {i}", lambda: getattr(a, f)(v) if f == "overlaps" else plain(a.at(v)), \
                        lambda: getattr(b, f)(v) if f == "overlaps" else plain(b.at(v))
            for lo, hi in ((p, q), (hit, end), (min(p, q), max(p, q))):
                yield f"overlap {lo} {hi} {i}", lambda: plain(a.overlap(lo, hi)), lambda: plain(b.overlap(lo, hi))
                yield f"envelop {lo} {hi} {i}", lambda: plain(a.envelop(lo, hi)), lambda: plain(b.envelop(lo, hi))
                yield f"overlaps {lo} {hi} {i}", lambda: a.overlaps(lo, hi), lambda: b.overlaps(lo, hi)
                yield f"slice {lo} {hi} {i}", lambda: plain(a[lo:hi]), lambda: plain(b[lo:hi])
            yield f"open slices {i}", lambda: [plain(a[:p]), plain(a[p:]), plain(a[:]), plain(a[p])], \
                lambda: [plain(b[:p]), plain(b[p:]), plain(b[:]), plain(b[p])]
    for rows in [[(5, 5)], [(6, 5)], [(1, 2), (1, 2)], [(1, 2, "a"), (1, 2, "b")], [(1,)], [("a", "b")], [(1, 2, [3])],
                 [(0, 10 ** 20)]]:
        yield f"tree {rows}", lambda: sorted(map(str, plain_list(intervaltree, rows))), \
            lambda: sorted(map(str, plain_list(port, rows)))


def plain_list(module, rows):
    return [tuple(iv) for iv in module.IntervalTree.from_tuples(rows)]


def benches():
    rng = random.Random(2)
    rows = [(b, b + rng.uniform(1, 20), i) for i, b in enumerate(rng.uniform(0, 10000) for _ in range(2000))]
    points = [rng.uniform(0, 10000) for _ in range(200)]
    a, b = intervaltree.IntervalTree.from_tuples(rows), port.IntervalTree.from_tuples(rows)
    few = rows[:4]
    yield ("Intervals at a point, 200 times in 2,000", lambda: [plain(a.at(p)) for p in points],
           lambda: [plain(b.at(p)) for p in points])
    yield ("Intervals in a range, 200 times in 2,000", lambda: [plain(a.overlap(p, p + 50)) for p in points],
           lambda: [plain(b.overlap(p, p + 50)) for p in points])
    yield ("Build a tree of 2,000 intervals", lambda: len(intervaltree.IntervalTree.from_tuples(rows)),
           lambda: len(port.IntervalTree.from_tuples(rows)))
    yield ("Build a tree of 4 intervals and ask once", lambda: plain(intervaltree.IntervalTree.from_tuples(few).at(5)),
           lambda: plain(port.IntervalTree.from_tuples(few).at(5)))
