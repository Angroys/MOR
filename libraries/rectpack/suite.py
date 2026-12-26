import random

import mor_ffi
import rectpack
import rectpack.maxrects

port = mor_ffi.load("rectpack")
ALGOS = ["MaxRects", "MaxRectsBl", "MaxRectsBssf", "MaxRectsBaf", "MaxRectsBlsf"]
SORTS = ["SORT_NONE", "SORT_AREA", "SORT_PERI", "SORT_DIFF", "SORT_SSIDE", "SORT_LSIDE", "SORT_RATIO"]

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Packing rectangles into larger ones, for example to cut boards",
    "license": "Apache-2.0",
    "url": "https://github.com/secnot/rectpack",
    "covers": "`newPacker` with the five MaxRects methods, all built-in orders and the bin choices BNF, BFF and BBF",
    "limits": "Only offline packing: no `Online` mode, no `Global` choice and no Guillotine or Skyline methods. Sizes are "
              "`int` or `float` up to 2**26, without `Decimal`. Bins have no `bid`.",
}


def pack(module, rects, bins, mode=2, algo="MaxRectsBssf", sort="SORT_AREA", rotation=True, **options):
    where = module.maxrects if module is rectpack else module
    p = module.newPacker(bin_algo=mode, pack_algo=getattr(where, algo), sort_algo=getattr(module, sort), rotation=rotation,
                         **options)
    for b in bins:
        p.add_bin(*b)
    for i, r in enumerate(rects):
        p.add_rect(*r, rid=f"r{i}")
    p.pack()
    return p.rect_list(), p.bin_list(), len(p)


def cases():
    rng = random.Random(1)
    for i in range(315):
        whole = i % 3 != 0
        def side(top): return rng.randrange(1, top) if whole else rng.uniform(0.1, top)  # noqa: E704
        rects = [(side(25), side(25)) for _ in range(rng.randrange(0, 40))]
        bins = [(side(60) + 5, side(60) + 5, rng.choice([1, 2, 3, float("inf"), 0])) for _ in range(rng.randrange(0, 5))]
        o = {"mode": i % 3 if i % 2 else rng.randrange(3), "algo": ALGOS[i % 5], "sort": SORTS[i % 7], "rotation": rng.random() < 0.6}
        yield f"{o} {i}", lambda: pack(rectpack, rects, bins, **o), lambda: pack(port, rects, bins, **o)
    same = [(5, 5)] * 30 + [(10, 5)] * 9
    for algo in ALGOS:
        yield f"equal sizes {algo}", lambda: pack(rectpack, same, [(20, 20, 9)], algo=algo), \
            lambda: pack(port, same, [(20, 20, 9)], algo=algo)
    for rects, bins, o in [([(0, 5)], [(9, 9)], {}), ([(5, 5)], [(9, -9)], {}), ([(5, 5)], [(9, 9)], {"mode": 7}),
                           ([(5, 5)], [(9, 9)], {"mode": 3}), ([("a", 5)], [(9, 9)], {}), ([(99, 5)], [(9, 9)], {})]:
        yield f"{rects} {bins} {o}", lambda: pack(rectpack, rects, bins, **o), lambda: pack(port, rects, bins, **o)


def benches():
    rng = random.Random(2)
    rects = [(rng.randrange(5, 60), rng.randrange(5, 60)) for _ in range(150)]
    few = [(100, 30), (40, 60), (30, 30), (70, 70), (100, 50), (30, 30)]
    bins = [(300, 200, float("inf"))]
    yield "150 rectangles, default options", lambda: pack(rectpack, rects, bins), lambda: pack(port, rects, bins)
    yield ("150 rectangles, bottom left, first fit", lambda: pack(rectpack, rects, bins, 1, "MaxRectsBl"),
           lambda: pack(port, rects, bins, 1, "MaxRectsBl"))
    yield "6 rectangles", lambda: pack(rectpack, few, bins), lambda: pack(port, few, bins)
