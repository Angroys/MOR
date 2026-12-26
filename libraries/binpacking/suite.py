import random

import binpacking
import mor_ffi

port = mor_ffi.load("binpacking")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Dividing weights over bins",
    "license": "MIT",
    "url": "https://github.com/benmaier/binpacking",
    "covers": "`to_constant_bin_number` and `to_constant_volume`, for lists, dictionaries and lists of tuples",
    "limits": "Weights must be `int` or `float` below 2**53. No CSV functions, no command line and none of the newer "
              "NumPy functions.",
}


def cases():
    rng = random.Random(1)
    for i in range(60):
        n = rng.randrange(0, 60)
        kind = i % 3
        w = [rng.randrange(1, 20) if kind == 0 else rng.uniform(0, 30) if kind == 1 else rng.choice([3, 2.5, 7, 0.1])
             for _ in range(n)]
        named = {f"k{j}": v for j, v in enumerate(w)}
        rows = [(f"r{j}", v, j) for j, v in enumerate(w)]
        bounds = rng.choice([{}, {}, {"lower_bound": 3}, {"upper_bound": 12.5}, {"lower_bound": 2, "upper_bound": 9}])
        bins, limit = rng.randrange(1, 9), rng.choice([5, 20, 31.5, 100])
        for f, arg in (("to_constant_bin_number", bins), ("to_constant_volume", limit)):
            a, b = getattr(binpacking, f), getattr(port, f)
            yield f"{f} list {i}", lambda: a(w, arg, **bounds), lambda: b(w, arg, **bounds)
            yield f"{f} dict {i}", lambda: [list(x.items()) for x in a(named, arg, **bounds)], \
                lambda: [list(x.items()) for x in b(named, arg, **bounds)]
            yield f"{f} rows {i}", lambda: a(rows, arg, weight_pos=1, **bounds), \
                lambda: b(rows, arg, weight_pos=1, **bounds)
            yield f"{f} key {i}", lambda: a(rows, arg, key=lambda r: -r[1]), lambda: b(rows, arg, key=lambda r: -r[1])
    for d, arg, options in [([1, 2], 0, {}), ([], 0, {}), ([1], -1, {}), (5, 2, {}), ([(1, 2)], 2, {}), (["a"], 2, {}),
                            ([1, 2], 2, {"lower_bound": 3, "upper_bound": 3}), ([1, 5], 2, {"lower_bound": 9}),
                            ([None], 2, {}), ([-3, 4, -1], 2, {}), ([1, "a"], 2, {"key": len}), ({}, 3, {}),
                            ([True, 2], 2, {}), ([10 ** 20], 2, {}), ([1, 2], 2.5, {})]:
        for f in ("to_constant_bin_number", "to_constant_volume"):
            yield f"{f} {d} {arg} {options}", lambda: getattr(binpacking, f)(d, arg, **options), \
                lambda: getattr(port, f)(d, arg, **options)


def benches():
    rng = random.Random(2)
    w = [rng.uniform(0.1, 30) for _ in range(2000)]
    named = {f"item {i}": v for i, v in enumerate(w)}
    small = [4, 8, 1, 4, 2, 1]
    yield ("Divide 2,000 weights over 20 bins", lambda: binpacking.to_constant_bin_number(w, 20),
           lambda: port.to_constant_bin_number(w, 20))
    yield ("Pack 2,000 weights into bins of 500", lambda: binpacking.to_constant_volume(w, 500),
           lambda: port.to_constant_volume(w, 500))
    yield ("Divide a dictionary with 2,000 weights over 20 bins", lambda: binpacking.to_constant_bin_number(named, 20),
           lambda: port.to_constant_bin_number(named, 20))
    yield ("Pack 6 weights", lambda: binpacking.to_constant_volume(small, 10), lambda: port.to_constant_volume(small, 10))
