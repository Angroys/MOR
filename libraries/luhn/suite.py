import random

import luhn
import mor_ffi

port = mor_ffi.load("luhn")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Luhn check digits, as on bank cards",
    "license": "MIT",
    "url": "https://github.com/mmcloughlin/luhn",
    "covers": "`checksum`, `verify`, `generate` and `append`",
    "limits": "ASCII text only. The original also takes digits of other scripts and lists of digits.",
}

NAMES = ("checksum", "verify", "generate", "append")


def digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def cases():
    rng = random.Random(1)
    texts = ["", "0", "7", "70", "356938035643809", "534618613411236", "4111111111111111", "0" * 30, "9" * 31, digits(rng, 2000)]
    texts += [digits(rng, rng.randrange(1, 25)) for _ in range(60)]
    texts += [luhn.append(digits(rng, 15)) for _ in range(20)]
    texts += [" ", "1 2", "12a", "-1", "1.5", "+", "4111 1111 1111 1111", "12\n", "1\0", "é1"]
    for text in texts:
        for name in NAMES:
            yield f"{name} {text!r}"[:60], lambda: getattr(luhn, name)(text), lambda: getattr(port, name)(text)


def benches():
    rng = random.Random(2)
    cards = [luhn.append(digits(rng, 15)) for _ in range(500)]
    starts = [c[:-1] for c in cards]
    long = digits(rng, 10_000)
    yield "Check 500 card numbers", lambda: [luhn.verify(c) for c in cards], lambda: [port.verify(c) for c in cards]
    yield ("Make 500 check digits", lambda: [luhn.generate(c) for c in starts], lambda: [port.generate(c) for c in starts])
    yield "Checksum of 10,000 digits", lambda: luhn.checksum(long), lambda: port.checksum(long)
