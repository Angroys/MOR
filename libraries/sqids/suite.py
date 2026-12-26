import random
import string

import mor_ffi
import sqids

port = mor_ffi.load("sqids")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Short text for numbers without offensive words, the successor of Hashids",
    "license": "MIT",
    "url": "https://sqids.org/python",
    "covers": "The `Sqids` class with `encode` and `decode`, any alphabet and the default or an own blocklist",
    "limits": "`decode` refuses text that stands for a number above 64 bits. The default blocklist is inside the port and "
              "cannot be read from Python.",
}


def cases():
    rng = random.Random(1)
    options = [{}, {"min_length": 10}, {"min_length": 255}, {"alphabet": "abc"}, {"alphabet": string.printable},
               {"alphabet": "0123456789abcdef", "min_length": 5}, {"blocklist": []},
               {"blocklist": ["86Rf07", "se8ojk", "ARsz1p", "Q8AI49", "5sQRZO"]}, {"blocklist": ["pnd", "PNd", "ab", "é12"]},
               {"alphabet": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "blocklist": ["sxnzkl", "\u212aabc"]}]
    for o in options:
        a, b = sqids.Sqids(**o), port.Sqids(**o)
        name = str(o)[:40]
        for _ in range(25):
            numbers = [rng.getrandbits(rng.choice([1, 7, 20, 40, 63])) for _ in range(rng.randrange(0, 7))]
            yield f"encode {name} {numbers}", lambda: a.encode(numbers), lambda: b.encode(numbers)
            try:
                text = a.encode(numbers)
            except ValueError:  # every attempt was blocked
                continue
            yield f"decode {name} {text[:30]}", lambda: a.decode(text), lambda: b.decode(text)
            odd = "".join(rng.choices(o.get("alphabet", sqids.constants.DEFAULT_ALPHABET), k=rng.randrange(1, 9)))
            yield f"decode {name} {odd!r}", lambda: a.decode(odd), lambda: b.decode(odd)
    a, b = sqids.Sqids(), port.Sqids()
    # The default blocklist changes some of these.
    yield "encode 0 to 30,000", lambda: [a.encode([i]) for i in range(30000)], lambda: [b.encode([i]) for i in range(30000)]
    yield ("encode pairs", lambda: [a.encode([i, j]) for i in range(100) for j in range(100)],
           lambda: [b.encode([i, j]) for i in range(100) for j in range(100)])
    yield "tuple", lambda: a.encode((1, 2)), lambda: b.encode((1, 2))
    for bad in [[-1], [2**63], [2**64], [2**63 - 1], ["1"], [1.5], [None], [True]]:
        yield f"encode {bad}", lambda: a.encode(bad), lambda: b.encode(bad)
    for text in ["", "*", "é", "86Rf0\n", "a", "aa", "z" * 60]:
        yield f"decode {text!r}", lambda: a.decode(text), lambda: b.decode(text)
    for o in [{"alphabet": "ab"}, {"alphabet": "aabc"}, {"alphabet": "ëabc"}, {"min_length": -1}, {"min_length": 256},
              {"min_length": "5"}, {"min_length": True}]:
        yield f"options {o}", lambda: sqids.Sqids(**o).encode([1]), lambda: port.Sqids(**o).encode([1])
    words = ["cnb", "bcn", "nbc", "ncb", "cbn", "bnc"] + ["".join(p) for p in ("abc", "acb", "bac", "bca", "cab", "cba")]
    for text in (words, [w + x for w in words for x in "abc"]):
        o = {"alphabet": "abc", "min_length": len(text[0]), "blocklist": text}
        for n in range(4):
            yield f"all blocked {len(text)} {n}", lambda: sqids.Sqids(**o).encode([n]), lambda: port.Sqids(**o).encode([n])


def benches():
    a, b = sqids.Sqids(), port.Sqids()
    texts = [a.encode([i]) for i in range(100_000, 100_500)]
    numbers = list(range(10))
    yield ("Encode 500 numbers", lambda: [a.encode([i]) for i in range(100_000, 100_500)],
           lambda: [b.encode([i]) for i in range(100_000, 100_500)])
    yield "Decode 500 texts", lambda: [a.decode(t) for t in texts], lambda: [b.decode(t) for t in texts]
    yield "Encode ten numbers in one text", lambda: a.encode(numbers), lambda: b.encode(numbers)
    yield ("Make a Sqids object", lambda: sqids.Sqids().encode([]), lambda: port.Sqids().encode([]))
