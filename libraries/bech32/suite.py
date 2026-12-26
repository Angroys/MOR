import random

import bech32
import mor_ffi

port = mor_ffi.load("bech32")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Bech32 text and segwit addresses, as in Bitcoin",
    "license": "MIT",
    "url": "https://github.com/fiatjaf/bech32",
    "covers": "`encode`, `decode`, `bech32_encode`, `bech32_decode` and `convertbits`",
    "limits": "The prefix must be ASCII. `convertbits` takes groups of 1 to 8 bits. Values must be a list, tuple, range "
              "or bytes, not an iterator. No Bech32m, like the original.",
}


def cases():
    rng = random.Random(1)
    texts = ["A12UEL5L", "a12uel5l", "abcdef1qpzry9x8gf2tvdw0s3jn54khce6mua7lmqqqxw", "?1ezyfcl", "", "1", "1nwldj5",
             "x1b4n0q5v", "li1dgmt3", "de1lg7wt\xff", "A1G7SGD8", "10a06t8", "1qzzfhee", "A12uEL5L", "\x201nwldj5",
             "\U0001f600", "\ud800", "a" * 84 + "1" + "q" * 10, "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4",
             "bc1zw508d6qejxtdg4y5r3zarvaryvqyzf3du", "BC1SW50QA3JX3S", "tb1pw508d6qejxtdg4y5r3zarqfsj6c3"]
    for text in texts:
        yield f"bech32_decode {text[:20]!r}", lambda: bech32.bech32_decode(text), lambda: port.bech32_decode(text)
        for hrp in ("bc", "tb"):
            yield f"decode {hrp} {text[:20]!r}", lambda: bech32.decode(hrp, text), lambda: port.decode(hrp, text)
    for _ in range(80):
        hrp = "".join(rng.choice("abcxyz1?09") for _ in range(rng.randrange(0, 12)))
        data = [rng.randrange(32) for _ in range(rng.randrange(0, 60))]
        yield f"bech32_encode {hrp}", lambda: bech32.bech32_encode(hrp, data), lambda: port.bech32_encode(hrp, data)
        text = bech32.bech32_encode(hrp, data)
        broken = list(text)
        broken[rng.randrange(len(broken))] = rng.choice("qpzryB1b")
        for t in (text, text.upper(), "".join(broken)):
            yield f"bech32_decode {t!r}", lambda: bech32.bech32_decode(t), lambda: port.bech32_decode(t)
    for _ in range(120):
        hrp = rng.choice(["bc", "tb", "BC", "", "b c"])
        version = rng.choice([0, 0, 0, 1, 2, 16, 17, 31, 32, 300])
        program = [rng.randrange(256) for _ in range(rng.choice([20, 32, 20, 32, 1, 2, 40, 41, 25]))]
        yield (f"encode {hrp!r} {version} {len(program)}", lambda: bech32.encode(hrp, version, program),
               lambda: port.encode(hrp, version, program))
        a, b = rng.randrange(1, 9), rng.randrange(1, 9)
        values = [rng.randrange(1 << a) for _ in range(rng.randrange(0, 40))]
        for pad in (True, False):
            yield (f"convertbits {a} {b} {pad} {len(values)}", lambda: bech32.convertbits(values, a, b, pad),
                   lambda: port.convertbits(values, a, b, pad))
    for values in ([1, 32], [-1], [256], [1, 300, 2]):
        yield f"convertbits {values}", lambda: bech32.convertbits(values, 5, 8), lambda: port.convertbits(values, 5, 8)
        yield f"encode {values}", lambda: bech32.encode("bc", 1, values), lambda: port.encode("bc", 1, values)
        yield f"bech32_encode {values}", lambda: bech32.bech32_encode("bc", values), lambda: port.bech32_encode("bc", values)


def benches():
    rng = random.Random(2)
    programs = [rng.randbytes(20) for _ in range(100)]
    addresses = [bech32.encode("bc", 0, p) for p in programs]
    yield ("Decode 100 segwit addresses", lambda: [bech32.decode("bc", a) for a in addresses],
           lambda: [port.decode("bc", a) for a in addresses])
    yield ("Encode 100 segwit addresses", lambda: [bech32.encode("bc", 0, p) for p in programs],
           lambda: [port.encode("bc", 0, p) for p in programs])
    yield "Decode one short text", lambda: bech32.bech32_decode("A12UEL5L"), lambda: port.bech32_decode("A12UEL5L")
