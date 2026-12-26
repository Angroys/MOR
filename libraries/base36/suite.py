import random

import base36
import mor_ffi

port = mor_ffi.load("base36")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Whole numbers as short text with the digits 0-9 and a-z",
    "license": "MIT",
    "url": "https://github.com/tonyseek/python-base36",
    "covers": "`dumps` and `loads`, with numbers of any size, signs, spaces and underscores",
    "limits": "`loads` takes ASCII only, so it refuses digits from other scripts, which Python's `int` accepts. "
              "The original's `loads` is Python's built-in `int(text, 36)`, which is C.",
}


def number(rng, bits):
    return rng.getrandbits(bits) * rng.choice([1, 1, 1, -1])


def cases():
    rng = random.Random(1)
    numbers = [0, 1, -1, 35, 36, 37282, -37282, 2**32, 2**63 - 1, 2**63, 2**64 - 1, 2**64, 2**64 + 1, 36**6, 36**12 - 1,
               36**12, 36**13, 36**24, 36**40 - 1, 2**4000, -10**900, True, False]
    numbers += [number(rng, rng.randrange(1, 70)) for _ in range(80)] + [number(rng, rng.randrange(70, 900)) for _ in range(60)]
    for n in numbers:
        yield f"dumps {n}"[:60], lambda: base36.dumps(n), lambda: port.dumps(n)
        text = base36.dumps(n)
        if rng.random() < 0.3:
            text = text.upper()
        yield f"loads {text}"[:60], lambda: base36.loads(text), lambda: port.loads(text)
    for bad in [1.5, "12", None, b"1"]:
        yield f"dumps {bad!r}", lambda: base36.dumps(bad), lambda: port.dumps(bad)
    for text in ["", " ", "-", "+", "--1", "+z", " 12 ", "\t\nzz\r\x0b\x0c", "\x1c1\x1f", "1_2", "_1", "1_", "1__2", "-_1", "- 1", "1 2", "a.b",
                 "0x1f", "0b1", "000", "-0", "00012", "a\0", "\0", "é", "٣", b"st3", b"", bytearray(b"Zz"), 5, None, 1.5,
                 "z" * 4300, "z" * 4301, "0" * 4301, "1_" * 3000 + "1"]:
        yield f"loads {text!r}"[:60], lambda: base36.loads(text), lambda: port.loads(text)
    letters = "0123456789abzABZ_ +-."
    for _ in range(150):
        text = "".join(rng.choice(letters) for _ in range(rng.randrange(1, 6)))
        yield f"loads {text!r}", lambda: base36.loads(text), lambda: port.loads(text)


def benches():
    rng = random.Random(2)
    ids = [rng.getrandbits(63) for _ in range(500)]
    texts = [base36.dumps(n) for n in ids]
    uuids = [rng.getrandbits(128) for _ in range(500)]
    large = rng.getrandbits(8192)
    yield "Write 500 numbers of 63 bits", lambda: [base36.dumps(n) for n in ids], lambda: [port.dumps(n) for n in ids]
    yield "Read 500 numbers of 63 bits", lambda: [base36.loads(t) for t in texts], lambda: [port.loads(t) for t in texts]
    yield "Write 500 numbers of 128 bits", lambda: [base36.dumps(n) for n in uuids], lambda: [port.dumps(n) for n in uuids]
    yield "Write a number of 8192 bits", lambda: base36.dumps(large), lambda: port.dumps(large)
