import copy
import pickle
import random

import mor_ffi
import runstats

port = mor_ffi.load("runstats")
TOLERANCE = 1e-9

LIBRARY = {
    "topic": "science",
    "purpose": "Mean, variance, skewness and regression of a stream of numbers",
    "license": "Apache-2.0",
    "url": "https://github.com/grantjenks/python-runstats",
    "covers": "`Statistics` and `Regression` with all their methods",
    "limits": "No `ExponentialStatistics`. Values become 64-bit floats, so a large whole number loses digits, and "
              "`minimum` returns a float. Results may differ in the last digits (1e-9). The original is its pure Python "
              "version, which is what pip installs for Python 3.11 on Linux.",
}
_NAMES = ("mean", "minimum", "maximum", "variance", "stddev", "skewness", "kurtosis")


def _all(s, names=_NAMES):
    return [len(s), list(s.get_state())] + [getattr(s, n)() for n in names]


def _values(rng):
    scale = rng.choice([1, 1000, 1e-3])
    return [rng.gauss(rng.randrange(-3, 4), 2) * scale for _ in range(rng.randrange(3, 60))]


def _pushed(module, values):
    s = module.Statistics()
    for v in values:
        s.push(v)
    return s


def cases():
    rng = random.Random(1)
    line = ("slope", "intercept", "correlation")
    for k in range(60):
        a, b = _values(rng), _values(rng)
        yield f"values {k}", lambda: _all(runstats.Statistics(a)), lambda: _all(port.Statistics(a))
        yield f"push {k}", lambda: _all(_pushed(runstats, b)), lambda: _all(_pushed(port, b))
        yield f"sum {k}", lambda: _all(runstats.Statistics(a) + runstats.Statistics(b)), \
            lambda: _all(port.Statistics(a) + port.Statistics(b))
        yield f"weight {k}", lambda: _all(3 * runstats.Statistics(a) * 0.5), lambda: _all(3 * port.Statistics(a) * 0.5)
        pairs = list(zip(a, b))
        yield f"regression {k}", lambda: _all(runstats.Regression(pairs), line), lambda: _all(port.Regression(pairs), line)
        yield f"regression sum {k}", lambda: _all(runstats.Regression(pairs) + runstats.Regression(pairs[:2]), line), \
            lambda: _all(port.Regression(pairs) + port.Regression(pairs[:2]), line)
    for name in _NAMES + ("__len__", "get_state"):
        for values in ([], [1.0], [2.0, 2.0], [1, 2, 4], [1.0, float("inf")], [float("nan"), 1.0], [1.0, float("nan")]):
            yield f"{name} {values}", lambda: getattr(runstats.Statistics(values), name)(), \
                lambda: getattr(port.Statistics(values), name)()
    for name in line:
        for values in ([], [(1, 2)], [(1, 2), (1, 3)], [(1, 2), (2, 2)]):
            yield f"{name} {values}", lambda: getattr(runstats.Regression(values), name)(), \
                lambda: getattr(port.Regression(values), name)()
    for ddof in (0, 1, 2, 3, 5):
        yield f"variance ddof {ddof}", lambda: runstats.Statistics([1, 2, 5]).variance(ddof), \
            lambda: port.Statistics([1, 2, 5]).variance(ddof)
        yield f"stddev ddof {ddof}", lambda: runstats.Statistics([1, 2, 5]).stddev(ddof), \
            lambda: port.Statistics([1, 2, 5]).stddev(ddof)
    empty = lambda m: (m.Statistics() + m.Statistics([1, 2])).get_state()  # noqa: E731
    yield "empty plus some", lambda: empty(runstats), lambda: empty(port)
    huge = lambda m: (m.Statistics([1e200]) + m.Statistics([-1e200])).get_state()  # noqa: E731
    yield "too large", lambda: huge(runstats), lambda: huge(port)
    for f in (copy.copy, copy.deepcopy, lambda s: pickle.loads(pickle.dumps(s))):
        yield "copy", lambda: _all(f(runstats.Statistics([1, 2, 7]))), lambda: _all(f(port.Statistics([1, 2, 7])))
    yield "text", lambda: runstats.Statistics(["a"]), lambda: port.Statistics(["a"])
    yield "push text", lambda: runstats.Statistics().push("a"), lambda: port.Statistics().push("a")


def benches():
    rng = random.Random(2)
    values = [rng.gauss(0, 1) for _ in range(10_000)]
    pairs = list(zip(values, reversed(values)))
    few = values[:1000]
    yield "Statistics of a list of 10,000 numbers", lambda: _all(runstats.Statistics(values)), \
        lambda: _all(port.Statistics(values))
    yield "Regression of 10,000 pairs", lambda: runstats.Regression(pairs).slope(), lambda: port.Regression(pairs).slope()
    yield "Add 1,000 numbers one by one", lambda: _pushed(runstats, few).variance(), \
        lambda: _pushed(port, few).variance()
