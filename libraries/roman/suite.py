import random

import mor_ffi
import roman

port = mor_ffi.load("roman")

LIBRARY = {
    "topic": "text",
    "purpose": "Roman numerals",
    "license": "ZPL-2.1",
    "url": "https://github.com/zopefoundation/roman",
    "covers": "`toRoman` and `fromRoman`, with the same exceptions. `toRomanMany` for a whole list is new",
    "limits": "`fromRoman` takes ASCII text only. A single call does so little that the call from Python is most of its time.",
}


def cases():
    for n in [*range(0, 60), *range(60, 5000, 37), 4999, 5000, -1, 10**30, 1.5, "4", True]:
        yield f"to {n!r}", lambda: roman.toRoman(n), lambda: port.toRoman(n)
    for n in range(0, 5000, 23):
        text = roman.toRoman(n)
        yield f"from {text}", lambda: roman.fromRoman(text), lambda: port.fromRoman(text)
    rng = random.Random(1)
    for _ in range(300):
        text = "".join(rng.choice("IVXLCDMivx") for _ in range(rng.randrange(1, 7)))
        yield f"from {text}", lambda: roman.fromRoman(text), lambda: port.fromRoman(text)
    for text in ["", " ", " xiv ", "XIV\n", "X IV", "N", "n", "NN", "MMMMM", "ABC", "\u2167", "\u0131"]:
        yield f"from {text!r}", lambda: roman.fromRoman(text), lambda: port.fromRoman(text)
    yield "N not special", lambda: roman.fromRoman("N", False), lambda: port.fromRoman("N", False)
    many = [rng.randrange(5000) for _ in range(500)]
    yield "a whole list", lambda: [roman.toRoman(n) for n in many], lambda: port.toRomanMany(many)


def benches():
    numbers = list(range(1, 4000, 4))
    texts = [roman.toRoman(n) for n in numbers]
    yield ("Read 1,000 numerals, one call each", lambda: [roman.fromRoman(t) for t in texts],
           lambda: [port.fromRoman(t) for t in texts])
    yield ("Write 1,000 numerals, one call each", lambda: [roman.toRoman(n) for n in numbers],
           lambda: [port.toRoman(n) for n in numbers])
    yield ("Write 1,000 numerals, whole list at once", lambda: [roman.toRoman(n) for n in numbers],
           lambda: port.toRomanMany(numbers))
