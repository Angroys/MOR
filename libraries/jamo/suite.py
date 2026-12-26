import contextlib
import io
import random

import jamo
import mor_ffi

port = mor_ffi.load("jamo")

LIBRARY = {
    "topic": "text",
    "purpose": "Hangul syllables to letters and back",
    "license": "Apache-2.0",
    "url": "https://github.com/JDongian/python-jamo",
    "covers": "`h2j`, `j2h`, `j2hcj`, `hcj2j` and their long names",
    "limits": "The small `is_...` and `get_jamo_class` tests are not included. Errors do not print to stderr.",
}


def quiet(f, *args):
    with contextlib.redirect_stderr(io.StringIO()):
        return f(*args)


def cases():
    rng = random.Random(1)
    texts = ["", "abc", "\ud55c\uad6d\uc5b4", "\u1100\u1161\u11a8", "\u3131\u314f", "\u1160\u115f", "\u3164", "\ud7ff\ua97d\u3130",
             "\U0001f600 \uac00", "\udc00"]
    texts += ["".join(chr(rng.choice([rng.randrange(0xAC00, 0xD7A4), rng.randrange(0x1100, 0x1200), rng.randrange(0x3130, 0x3190),
                                      rng.randrange(32, 127)])) for _ in range(rng.randrange(1, 9))) for _ in range(300)]
    texts += [chr(c) for r in [(0x1100, 0x1200), (0xA95E, 0xA980), (0xD7A2, 0xD800), (0x312F, 0x3191)] for c in range(*r)]
    for t in texts:
        name = ascii(t)
        yield f"h2j {name}", lambda: jamo.h2j(t), lambda: port.h2j(t)
        yield f"j2hcj {name}", lambda: quiet(jamo.j2hcj, t), lambda: port.j2hcj(t)
        if len(t) == 1:
            for p in ["lead", "vowel", "tail", "other"]:
                yield f"hcj2j {name} {p}", lambda: quiet(jamo.hcj2j, t, p), lambda: port.hcj2j(t, p)
    letters = [chr(c) for r in [(0x1100, 0x1200), (0x3131, 0x3164)] for c in range(*r)] + ["a", "\uac00"]
    for _ in range(3000):
        args = [rng.choice(letters) for _ in range(rng.randrange(2, 4))]
        yield f"j2h {ascii(args)}", lambda: quiet(jamo.j2h, *args), lambda: port.j2h(*args)
    for _ in range(500):
        args = [chr(rng.randrange(0x1100, 0x1113)), chr(rng.randrange(0x314F, 0x3164)), chr(rng.randrange(0x3131, 0x314F))]
        yield f"j2h {ascii(args)}", lambda: quiet(jamo.j2h, *args), lambda: port.j2h(*args)
    for args in [("\u1100", "\u1161", 0), ("\u1100", "\u1161", ""), ("", "\u1161"), ("ab", "\u1161"), (1, 2)]:
        yield f"j2h {ascii(args)}", lambda: quiet(jamo.j2h, *args), lambda: port.j2h(*args)


def benches():
    rng = random.Random(2)
    text = "".join(chr(rng.randrange(0xAC00, 0xD7A4)) if i % 5 else " " for i in range(5000))
    letters = jamo.h2j(text)
    parts = [tuple(jamo.h2j(c)) for c in text if c != " "][:1000]
    yield "Split 4,000 syllables", lambda: jamo.h2j(text), lambda: port.h2j(text)
    yield "Letters to compatibility letters", lambda: jamo.j2hcj(letters), lambda: port.j2hcj(letters)
    yield "Join 1,000 syllables, one call each", lambda: [jamo.j2h(*p) for p in parts], lambda: [port.j2h(*p) for p in parts]
