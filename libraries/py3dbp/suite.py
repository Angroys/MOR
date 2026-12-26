import random
from decimal import Decimal

import mor_ffi
import py3dbp

port = mor_ffi.load("py3dbp")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Packing boxes into bins in three dimensions",
    "license": "MIT",
    "url": "https://github.com/enzoruiz/3dbinpacking",
    "covers": "`Packer.pack` with all its options, and `Bin` and `Item` with their volumes, weights and `string`",
    "limits": "`Bin.put_item` and `Packer.pack_to_bin` can not be called on their own. Sizes must stay below 2,147,483,648 "
              "units of the last decimal, which is 2,147,483 with the usual three decimals, and there can be 9 decimals at "
              "most.",
}


def packer(module, bins, items):
    p = module.Packer()
    for b in bins:
        p.add_bin(module.Bin(*b))
    for i in items:
        p.add_item(module.Item(*i))
    return p


def show(p):
    return ([(b.string(), [i.string() for i in b.items], [i.string() for i in b.unfitted_items], b.get_total_weight())
             for b in p.bins], [i.string() for i in p.items], p.total_items)


def once(module, bins, items, **options):
    p = packer(module, bins, items)
    p.pack(**options)
    return show(p)


def twice(module, bins, items, more, first, second):
    p = packer(module, bins, items)
    p.pack(**first)
    for i in more:
        p.add_item(module.Item(*i))
    p.pack(**second)
    return show(p)


def twin(module, **options):
    """The same box and the same bin twice."""
    p = packer(module, [("b", 5, 5, 5, 100)], [("a", 1, 2, 3, 1), ("c", 2, 2, 2, 2)])
    p.items.append(p.items[0])
    p.bins.append(p.bins[0])
    p.pack(**options)
    return show(p)


README_BINS = [("small-envelope", 11.5, 6.125, 0.25, 10), ("large-envelope", 15.0, 12.0, 0.75, 15),
               ("small-box", 8.625, 5.375, 1.625, 70.0), ("medium-box", 11.0, 8.5, 5.5, 70.0),
               ("medium-2-box", 13.625, 11.875, 3.375, 70.0), ("large-box", 12.0, 12.0, 5.5, 70.0),
               ("large-2-box", 23.6875, 11.75, 3.0, 70.0)]
README_ITEMS = [(f"{g}g [powder {n}]", *size, w) for n, (g, size, w) in enumerate(
    [(50, (3.9370, 1.9685, 1.9685), 1)] * 3 + [(250, (3.9370, 1.9685, 1.9685), w) for w in (2, 3, 0.5)]
    + [(250, (7.8740, 3.9370, 1.9685), w) for w in (4, 5, 6)])]


def order(rng, n):
    """Parcels with sizes in centimetres, and the boxes of a shop."""
    items = [(f"item {i}", round(rng.uniform(3, 30), 1), round(rng.uniform(3, 30), 1), round(rng.uniform(2, 20), 1),
              round(rng.uniform(0.1, 3), 2)) for i in range(n)]
    bins = [("S", 30, 20, 15, 5), ("M", 45, 35, 25, 15), ("L", 60, 40, 40, 30), ("XL", 80, 60, 50, 40)]
    return bins, items


def cases():
    rng = random.Random(1)
    for big in (False, True):
        for out in (False, True):
            for d in (0, 1, 3, 5):
                o = {"bigger_first": big, "distribute_items": out, "number_of_decimals": d}
                yield f"readme {o}", lambda: once(py3dbp, README_BINS, README_ITEMS, **o), \
                    lambda: once(port, README_BINS, README_ITEMS, **o)
            yield f"twin {big} {out}", lambda: twin(py3dbp, bigger_first=big, distribute_items=out), \
                lambda: twin(port, bigger_first=big, distribute_items=out)
    draws = [lambda: rng.randrange(1, 6), lambda: rng.uniform(0.5, 9), lambda: round(rng.uniform(1, 5), 1),
             lambda: str(rng.randrange(1, 40) / 8), lambda: Decimal(rng.randrange(1, 90000)) / 10000]
    for k in range(200):
        draw = draws[k % len(draws)]
        limit = rng.choice([5, 30, 1000])
        items = [(f"i{i}", draw(), draw(), draw(), draw()) for i in range(rng.randrange(0, 25))]
        bins = [(f"b{i}", rng.randrange(2, 14), rng.uniform(2, 14), rng.randrange(2, 14), limit)
                for i in range(rng.randrange(0, 5))]
        o = {"bigger_first": rng.random() < 0.5, "distribute_items": rng.random() < 0.5,
             "number_of_decimals": rng.choice([0, 1, 2, 3, 3, 3, 6, 9])}
        yield f"random {k} {o}", lambda: once(py3dbp, bins, items, **o), lambda: once(port, bins, items, **o)
        if k % 4 == 0:
            more = [(f"m{i}", draw(), draw(), draw(), draw()) for i in range(5)]
            second = dict(o, bigger_first=not o["bigger_first"])
            yield f"twice {k} {o}", lambda: twice(py3dbp, bins, items, more, o, second), \
                lambda: twice(port, bins, items, more, o, second)
    for k in range(8):
        bins, items = order(rng, 40)
        o = {"bigger_first": k % 2 == 0, "distribute_items": k % 4 < 2}
        yield f"order {k}", lambda: once(py3dbp, bins, items, **o), lambda: once(port, bins, items, **o)
    box = ("b", 10, 10, 10, 10)
    for items in [[("n", -1, 2, 3, 1), ("m", 1, 2, 3, 1)], [("n", -1, -2, 3, -1), ("m", 0, 0, 0, 0), ("z", 0, 0, 0, 0)],
                  [("n", "x", 1, 1, 1)], [("n", None, 1, 1, 1)], [("n", float("nan"), 1, 1, 1)], [("n", 1, 1, 1, float("inf"))],
                  [("n", 1e30, 1, 1, 1)], [("n", 10 ** 7, 1, 1, 1)], [("n", 2147483, 2147483, 2147483, 1)],
                  [("é \u4e2d", 1, 2, 3, 4)], [("n", 10, 10, 10, 10)], [("n", 10, 10, 10, 10.0004)], [("n", 10.0005, 10, 10, 1)],
                  [("n", 10.0006, 10, 10, 1)], [("n", True, 1, 1, 1)]]:
        yield f"box {items}", lambda: once(py3dbp, [box], items), lambda: once(port, [box], items)
        yield f"boxes {items}", lambda: once(py3dbp, [box, box], items, bigger_first=True), \
            lambda: once(port, [box, box], items, bigger_first=True)
    for i in (("a", 1.5, 2, 2.25, 1), ("a", Decimal("1.0005"), 1, 1, 2), ("a", "1", 1, 1, 1)):
        yield f"item {i}", lambda: py3dbp.Item(*i).string(), lambda: port.Item(*i).string()
        yield f"bin {i}", lambda: (py3dbp.Bin(*i).string(), py3dbp.Bin(*i).get_total_weight()), \
            lambda: (port.Bin(*i).string(), port.Bin(*i).get_total_weight())
    for d in (-1, 10, 28, 40, "3"):
        yield f"decimals {d}", lambda: once(py3dbp, [box], [("a", 1, 2, 3, 4)], number_of_decimals=d), \
            lambda: once(port, [box], [("a", 1, 2, 3, 4)], number_of_decimals=d)


def packed(module, bins, items, **options):
    p = packer(module, bins, items)
    p.pack(**options)
    return [([i.name for i in b.items], [i.position for i in b.items], len(b.unfitted_items)) for b in p.bins]


def benches():
    rng = random.Random(2)
    bins, items = order(rng, 40)
    crate, many = [("crate", 200, 150, 150, 5000)], order(rng, 150)[1]
    yield ("Pack an order of 40 boxes into 4 bins", lambda: packed(py3dbp, bins, items, bigger_first=True, distribute_items=True),
           lambda: packed(port, bins, items, bigger_first=True, distribute_items=True))
    yield ("Pack the 9 boxes of the README into 7 bins", lambda: packed(py3dbp, README_BINS, README_ITEMS),
           lambda: packed(port, README_BINS, README_ITEMS))
    yield ("Pack 150 boxes into a crate", lambda: packed(py3dbp, crate, many, bigger_first=True),
           lambda: packed(port, crate, many, bigger_first=True))
