import random

import mor_ffi
import toposort

port = mor_ffi.load("toposort")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Sorting items so that each comes after what it depends on",
    "license": "Apache-2.0",
    "url": "https://gitlab.com/ericvsmith/toposort",
    "covers": "`toposort`, `toposort_flatten` and `CircularDependencyError`",
    "limits": "With `sort=False` the order inside one level can differ, because it is the order of a Python set. "
              "Long chains gain most, and from a better method: the original rebuilds its data for every level.",
}


def until_error(module, data):
    """The levels, and what is left on a circle."""
    levels = []
    try:
        for level in module.toposort(data):
            levels.append(level)
    except module.CircularDependencyError as e:
        return levels, e.data
    return levels, None


def graph(rng, n, edges, circle=False):
    data = {}
    for _ in range(edges):
        a, b = rng.randrange(n), rng.randrange(n)
        if not circle and a < b:
            a, b = b, a
        data.setdefault(a, set()).add(b)
    return data


def cases():
    rng = random.Random(1)
    for i in range(120):
        n = rng.randrange(1, 60)
        data = graph(rng, n, rng.randrange(0, 3 * n), circle=i % 3 == 0)
        yield f"graph {i}", lambda: until_error(toposort, data), lambda: until_error(port, data)
        yield f"flat {i}", lambda: toposort.toposort_flatten(data), lambda: port.toposort_flatten(data)
        yield f"unsorted {i}", lambda: sorted(toposort.toposort_flatten(data, sort=False)), \
            lambda: sorted(port.toposort_flatten(data, sort=False))
    for data in [{}, {1: set()}, {1: {1}}, {1: {2}, 2: {1}}, {"a": ["b", "b", "c"]}, {"a": "bc", "b": ()}, {1: {"x"}},
                 {1: {2.0}, 2: {3}}, {1: [[2]]}, {1: 5}, {(1, 2): {None}}, None]:
        yield f"levels {data}", lambda: until_error(toposort, data), lambda: until_error(port, data)
        yield f"flat {data}", lambda: toposort.toposort_flatten(data), lambda: port.toposort_flatten(data)


def benches():
    rng = random.Random(2)
    typical = graph(rng, 2000, 6000)
    small = {2: {11}, 9: {11, 8}, 10: {11, 3}, 11: {7, 5}, 8: {7, 3}}
    chain = {i: {i - 1} for i in range(1, 1000)}
    yield ("2,000 items with 6,000 dependencies", lambda: list(toposort.toposort(typical)),
           lambda: list(port.toposort(typical)))
    yield "8 items", lambda: list(toposort.toposort(small)), lambda: list(port.toposort(small))
    yield "A chain of 1,000 items", lambda: list(toposort.toposort(chain)), lambda: list(port.toposort(chain))
