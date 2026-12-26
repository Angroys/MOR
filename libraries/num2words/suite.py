import random

import mor_ffi
from num2words import num2words

port = mor_ffi.load("num2words")

LIBRARY = {
    "topic": "text",
    "purpose": "Numbers written as words",
    "license": "LGPL-2.1",
    "url": "https://github.com/savoirfairelinux/num2words",
    "covers": "`num2words` in English for cardinals, ordinals, ordinal numbers and years, from int, float or whole-number text",
    "limits": "English only. No currency, no `Decimal`, no extra options, and floats only up to 2**53 with at most 17 "
              "decimal places.",
}


def cases():
    rng = random.Random(1)
    numbers = [*range(0, 131), 200, 999, 1000, 1001, 1010, 1099, 1100, 1900, 1905, 2000, 2005, 2010, 9999, 10000, 10**6,
               10**6 + 1, 10**6 + 1000, 10**9 + 10**6, 10**12 - 1, 10**33, 10**303, 10**306 - 1, 10**306, -1, -44, -1500]
    numbers += [rng.randrange(10 ** rng.randrange(1, 60)) for _ in range(300)]
    for n in numbers:
        for to in ["cardinal", "ordinal", "ordinal_num", "year"]:
            yield f"{to} {n}", lambda: num2words(n, to=to), lambda: port.num2words(n, to=to)
    floats = [0.5, 1.0, 1.5, -0.5, -1.5, 3.14159, 0.1, 0.01, 2.675, 1e-5, 1e15, 1e22, 100.0, 0.30000000000000004]
    floats += [round(rng.uniform(-1000, 1000), rng.randrange(1, 9)) for _ in range(300)]
    floats += [rng.random() for _ in range(100)]
    for x in floats:
        yield f"float {x}", lambda: num2words(x), lambda: port.num2words(x)
        yield f"ordinal {x}", lambda: num2words(x, ordinal=True), lambda: port.num2words(x, ordinal=True)
    for text in ["42", "-7", "0012", "x", "1.5"]:
        yield f"text {text}", lambda: num2words(text), lambda: port.num2words(text)
    yield "unknown kind", lambda: num2words(1, to="poem"), lambda: port.num2words(1, to="poem")


def benches():
    rng = random.Random(2)
    numbers = [rng.randrange(10**9) for _ in range(200)]
    yield "200 numbers below a billion", lambda: [num2words(n) for n in numbers], lambda: [port.num2words(n) for n in numbers]
    yield ("200 ordinals", lambda: [num2words(n, ordinal=True) for n in numbers],
           lambda: [port.num2words(n, ordinal=True) for n in numbers])
    yield "The number 7", lambda: num2words(7), lambda: port.num2words(7)
    yield "The float 3.14", lambda: num2words(3.14), lambda: port.num2words(3.14)
