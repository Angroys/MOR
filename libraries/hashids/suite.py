import random
import string

import hashids
import mor_ffi

port = mor_ffi.load("hashids")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Short text for database numbers, such as in links",
    "license": "MIT",
    "url": "https://hashids.org/python/",
    "covers": "The `Hashids` class: `encode`, `decode`, `encode_hex` and `decode_hex`",
    "limits": "ASCII alphabets and numbers below 2**64 only: `decode` refuses text that stands for a larger number. The old names `encrypt` and `decrypt` are missing.",
}


def cases():
    rng = random.Random(1)
    options = [{}, {"salt": "this is my salt"}, {"salt": "a", "min_length": 8}, {"min_length": 30},
               {"salt": "sälz €\U0001f600", "min_length": 100}, {"alphabet": "abcdefghijkl0123456", "salt": "arbitrary salt"},
               {"alphabet": "cfhistuCFHISTUab"}, {"alphabet": "cfhistuCFHISTU01", "min_length": 25, "salt": "x"},
               {"alphabet": string.printable[:94], "min_length": 12}, {"alphabet": "0123456789abdegj", "salt": "q" * 200},
               {"min_length": -5}, {"min_length": 1000, "salt": "z"}]
    for o in options:
        a, b = hashids.Hashids(**o), port.Hashids(**o)
        name = str(o)[:40]
        for _ in range(18):
            numbers = [rng.getrandbits(rng.choice([1, 7, 20, 40, 64])) for _ in range(rng.randrange(0, 7))]
            yield f"encode {name} {numbers}", lambda: a.encode(*numbers), lambda: b.encode(*numbers)
            text = a.encode(*numbers)
            yield f"decode {name} {text[:30]}", lambda: a.decode(text), lambda: b.decode(text)
            if text:
                broken = list(text)
                broken[rng.randrange(len(broken))] = rng.choice("abcfhiz019")
                broken = "".join(broken)
                yield f"decode {name} {broken[:30]}", lambda: a.decode(broken), lambda: b.decode(broken)
        yield f"hex {name}", lambda: a.encode_hex("507f1f77bcf86cd799439011"), lambda: b.encode_hex("507f1f77bcf86cd799439011")
        text = a.encode_hex("507f1f77bcf86cd799439011")
        yield f"from hex {name}", lambda: a.decode_hex(text), lambda: b.decode_hex(text)
    a, b = hashids.Hashids("s"), port.Hashids("s")
    for text in ["", "é", "a", "c", "cc", "ccccccc", " ", "z" * 40, "\ud800", None, 5, b"ab"]:
        yield f"decode {text!r}", lambda: a.decode(text), lambda: b.decode(text)
    for values in [(-1,), (1, -1), ("5",), ("x",), (1.5,), (2.0,), (None,), (True,), (2**64,), (2**64 - 1,), ()]:
        yield f"encode {values}", lambda: a.encode(*values), lambda: b.encode(*values)
    yield "decode above 64 bits", lambda: a.decode(a.encode(2**70)), lambda: b.decode(a.encode(2**70))
    for text in ["xyz", "", "12", "f" * 30]:
        yield f"encode_hex {text}", lambda: a.encode_hex(text), lambda: b.encode_hex(text)
    for alphabet in ["", "abc", "cfhistuCFHISTUa", "aabbccddeeffgghh"]:
        yield (f"alphabet {alphabet}", lambda: hashids.Hashids(alphabet=alphabet).encode(1),
               lambda: port.Hashids(alphabet=alphabet).encode(1))


def benches():
    a, b = hashids.Hashids("salt", 8), port.Hashids("salt", 8)
    texts = [a.encode(i) for i in range(100_000, 100_500)]
    numbers = list(range(10))
    yield ("Encode 500 numbers", lambda: [a.encode(i) for i in range(100_000, 100_500)],
           lambda: [b.encode(i) for i in range(100_000, 100_500)])
    yield "Decode 500 texts", lambda: [a.decode(t) for t in texts], lambda: [b.decode(t) for t in texts]
    yield "Encode ten numbers in one text", lambda: a.encode(*numbers), lambda: b.encode(*numbers)
    yield "Make a Hashids object", lambda: hashids.Hashids("salt", 8)._min_length, lambda: port.Hashids("salt", 8)._min_length
