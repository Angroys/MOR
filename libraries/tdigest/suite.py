import random

import mor_ffi
import numpy
from tdigest import TDigest

port = mor_ffi.load("tdigest")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Percentiles of a stream of numbers from a small summary",
    "license": "MIT",
    "url": "https://github.com/CamDavidsonPilon/tdigest",
    "covers": "`TDigest` with `update`, `batch_update`, `compress`, `percentile`, `cdf`, `trimmed_mean`, `+` and the "
              "conversions from and to dictionaries. The same seed of `random` gives the same digest",
    "limits": "Values must be finite `int` or `float` and weights must not be negative. The tree of centroids, `digest.C`, "
              "is not available. A `K` divided by `delta` that is too small for the digest to shrink is refused after 200 "
              "tries within each other. The original ends in a `RecursionError` there.",
}


def summary(d):
    q = [0, 0.1, 1, 5, 25, 50, 75, 90, 99, 99.9, 100]
    if not len(d):
        return d.to_dict(), repr(d), d.cdf(1), d.trimmed_mean(1, 2)
    low, high = d.percentile(0), d.percentile(100)
    points = [low - 1, low, (low + high) / 2, high, high + 1, 0, d.percentile(30)]
    return (d.to_dict(), repr(d), len(d), [d.percentile(p) for p in q], [d.cdf(x) for x in points],
            [d.trimmed_mean(a, b) for a, b in ((0, 100), (10, 90), (25.5, 26), (99, 100), (0.001, 0.002), (200, 300))],
            list(d)[:3])


def run(cls, seed, steps, **options):
    """Does the steps after random.seed, and also returns the next random number."""
    random.seed(seed)
    d = cls(**options)
    for kind, *args in steps:
        if kind == "add":
            other = cls(**options)
            other.batch_update(*args)
            d = d + other
        else:
            getattr(d, kind)(*args)
    return summary(d), random.random()


def cases():
    rng = random.Random(1)
    draws = {"uniform": rng.random, "gauss": lambda: rng.gauss(0, 100), "whole": lambda: rng.randrange(40),
             "tail": lambda: rng.expovariate(1) ** 4, "halves": lambda: rng.randrange(-20, 20) / 2}
    sizes = [0, 1, 2, 3, 10, 100, 1000, 3000]
    for k in range(80):
        name = rng.choice(list(draws))
        draw = draws[name]
        n = sizes[k % len(sizes)]
        xs = [draw() for _ in range(n)]
        options = rng.choice([{}, {}, {"delta": 0.1}, {"delta": 0.05, "K": 5}, {"delta": 0.001}, {"K": 100}, {"delta": 0.3, "K": 40}])
        w = rng.choice([1, 1, 3, 2.0, 0.5, 0.1])
        yield f"batch {name} {n} {options} {w}", lambda: run(TDigest, k, [("batch_update", xs, w)], **options), \
            lambda: run(port.TDigest, k, [("batch_update", xs, w)], **options)
        steps = [("update", x, rng.choice([1, 1, 2, w])) for x in xs[:1500]]
        yield f"update {name} {n} {options} {w}", lambda: run(TDigest, k, steps, **options), \
            lambda: run(port.TDigest, k, steps, **options)
        ys = [draw() for _ in range(n // 2)]
        mixed = [("batch_update", xs), ("add", ys), ("update", 3), ("compress",), ("batch_update", ys, 2)]
        yield f"mixed {name} {n} {options}", lambda: run(TDigest, k, mixed, **options), \
            lambda: run(port.TDigest, k, mixed, **options)
    gen = numpy.random.default_rng(2)
    for k in range(6):
        xs = gen.normal(size=5000) if k % 2 else gen.random(8000)
        yield f"numpy {k}", lambda: run(TDigest, k, [("batch_update", xs)]), lambda: run(port.TDigest, k, [("batch_update", xs)])
    ordered = list(range(4000))
    yield "ascending", lambda: run(TDigest, 1, [("batch_update", ordered)]), lambda: run(port.TDigest, 1, [("batch_update", ordered)])
    yield "descending", lambda: run(TDigest, 1, [("batch_update", ordered[::-1])]), \
        lambda: run(port.TDigest, 1, [("batch_update", ordered[::-1])])
    d = {"K": 25, "delta": 0.01, "centroids": [{"c": 1.0, "m": 1.0}, {"c": 1.0, "m": 2.0}, {"c": 1.0, "m": 3.0}]}
    yield "from a dictionary", lambda: run(TDigest, 1, [("update", 1), ("update", 2), ("update_from_dict", d)]), \
        lambda: run(port.TDigest, 1, [("update", 1), ("update", 2), ("update_from_dict", d)])
    for steps in [[("update", "x")], [("update", None)], [("batch_update", 5)], [("batch_update", ["a"])], [("percentile", -1)],
                  [("percentile", 101)], [("percentile", 50)], [("trimmed_mean", 5, 5)], [("update", 1, 0), ("update", 2)],
                  [("update", 1, 5), ("update", 2, 0)], [("update", 1e300), ("update", -1e300), ("update", 5)],
                  [("update", float("nan"))], [("update", 1), ("update", float("inf"))], [("update", 1), ("update", 2, -1)],
                  [("update", True), ("update", 0)], [("update", 2 ** 60 + 1)], [("compress",)], [("percentile", float("nan"))],
                  [("update_from_dict", {})]]:
        yield f"{steps}", lambda: run(TDigest, 1, steps), lambda: run(port.TDigest, 1, steps)


def benches():
    rng = random.Random(2)
    xs = [rng.gauss(0, 1) for _ in range(5000)]
    a, b = TDigest(), port.TDigest()
    for d in (a, b):
        random.seed(1)
        d.batch_update(xs)
    q = list(range(101))

    def batch(cls):
        random.seed(1)
        d = cls()
        d.batch_update(xs)
        return d.percentile(50), d.percentile(99)

    def single(cls):
        random.seed(1)
        d = cls()
        for x in xs[:1000]:
            d.update(x)
        return d.percentile(50), d.percentile(99)

    yield "Digest of 5,000 numbers at once", lambda: batch(TDigest), lambda: batch(port.TDigest)
    yield "1,000 numbers one at a time", lambda: single(TDigest), lambda: single(port.TDigest)
    yield "101 percentiles", lambda: [a.percentile(p) for p in q], lambda: [b.percentile(p) for p in q]
