import random

import mor_ffi
import natsort

port = mor_ffi.load("natsort")

LIBRARY = {
    "topic": "text",
    "purpose": "Natural sort order, with a2 before a10",
    "license": "MIT",
    "url": "https://github.com/SethMMorton/natsort",
    "covers": "`natsorted` and `index_natsorted` for text, with `key`, `reverse` and `ns.IGNORECASE`",
    "limits": "Text only, up to 4,300 characters each. No floats, signs, paths or locale. Measured without the optional "
              "`fastnumbers` package.",
}


def cases():
    rng = random.Random(1)
    lists = [[], ["a"], ["", "a", "1", ""], ["a10", "a9", "a1"], ["a01", "a1", "a001", "a1 "], ["1.10", "1.9", "1.9.1", "1"],
             ["Banana", "apple", "banana", "Apple", "10", "9"], ["\u00e9", "e", "f", "z\u0301", "\u00c9"], ["\u0663", "2"], ["a\nb", "a"],
             ["x" + "9" * 30, "x1" + "0" * 30], ["a", 1], [2, 1], ["\u4e09", "a"], ["\u00df1", "ss2", "\u1e9e0"], ["9" * 4301, "1"]]
    for _ in range(400):
        letters = rng.choice(["ab01", "aB019 ", "abAB012.-_/", "a\u00e9\u00df09", "0 1"])
        lists.append(["".join(rng.choice(letters) for _ in range(rng.randrange(0, 9))) for _ in range(rng.randrange(1, 40))])
    for x in lists:
        name = ascii(x)[:80]
        for reverse in [False, True]:
            for a, b in [(natsort.ns.DEFAULT, port.ns.DEFAULT), (natsort.ns.IGNORECASE, port.ns.IGNORECASE)]:
                yield (f"sorted {name}", lambda: natsort.natsorted(x, reverse=reverse, alg=a),
                       lambda: port.natsorted(x, reverse=reverse, alg=b))
            yield (f"index {name}", lambda: natsort.index_natsorted(x, reverse=reverse),
                   lambda: port.index_natsorted(x, reverse=reverse))
        yield (f"key {name}", lambda: natsort.natsorted(x, key=lambda s: s[::-1]), lambda: port.natsorted(x, key=lambda s: s[::-1]))


def benches():
    rng = random.Random(2)
    files = [f"scan-{rng.randrange(5000)}/page{rng.randrange(300)}.png" for _ in range(5000)]
    words = ["".join(rng.choice("abcdefgh") for _ in range(8)) for _ in range(5000)]
    yield "Sort 5,000 file names", lambda: natsort.natsorted(files), lambda: port.natsorted(files)
    yield "Sort 5,000 words without numbers", lambda: natsort.natsorted(words), lambda: port.natsorted(words)
    yield "Sort 5 names", lambda: natsort.natsorted(files[:5]), lambda: port.natsorted(files[:5])
