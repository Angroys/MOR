import random

import mor_ffi
import wcwidth

port = mor_ffi.load("wcwidth")

LIBRARY = {
    "topic": "text",
    "purpose": "How many terminal cells a text takes",
    "license": "MIT",
    "url": "https://github.com/jquast/wcwidth",
    "covers": "`wcwidth` and `wcswidth`, also with `n` and `ambiguous_width`",
    "limits": "No `wcstwidth`, `width`, wrapping or escape sequences. The original has a compiled part.",
    "compiled": True,
}
SPECIAL = [0x200D, 0xFE0F, 0xFE0E, 0x1F1FA, 0x1F1F8, 0x1F3FB, 0x1F3FF, 0x1F468, 0x1F469, 0x2764, 0x231A, 0x23, 0x31, 0x20E3, 0x94D,
           0x915, 0x93F, 0xBCD, 0x1100, 0x1161, 0x11A8, 0x301, 0xAD, 0x3042, 0x1039, 0x1B, 0xA9, 0xB1, 0xE33, 0x903]


def cases():
    rng = random.Random(1)
    for c in [*range(0, 0x3500), *range(0xA900, 0xAC10), *range(0xD7A0, 0xE010), *range(0xF8F0, 0x10010),
              *range(0x1F000, 0x1FC00), *range(0x10000, 0x110000, 997), 0x2FFFD, 0x2FFFE, 0x3FFFD, 0xE0001, 0x10FFFF]:
        yield f"character {c:x}", lambda: wcwidth.wcwidth(chr(c)), lambda: port.wcwidth(chr(c))
        yield f"text {c:x}", lambda: wcwidth.wcswidth("x" + chr(c) + "y"), lambda: port.wcswidth("x" + chr(c) + "y")
    for c in range(0xA0, 0x2700):
        yield f"wide {c:x}", lambda: wcwidth.wcwidth(chr(c), ambiguous_width=2), lambda: port.wcwidth(chr(c), ambiguous_width=2)
    texts = ["", "abc", "a\tb", "\0", "\u30b3\u30f3\u30cb\u30c1\u30cf, \u30bb\u30ab\u30a4!"]
    for _ in range(6000):
        pool = SPECIAL if rng.random() < 0.7 else SPECIAL + [rng.randrange(0x20, 0x20000) for _ in range(20)]
        texts.append("".join(chr(rng.choice(pool)) for _ in range(rng.randrange(1, 9))))
    for t in texts:
        yield f"text {ascii(t)}", lambda: wcwidth.wcswidth(t), lambda: port.wcswidth(t)
        n, wide = rng.randrange(-1, 7), rng.randrange(0, 4)
        yield (f"text {ascii(t)} {n} {wide}", lambda: wcwidth.wcswidth(t, n, ambiguous_width=wide),
               lambda: port.wcswidth(t, n, ambiguous_width=wide))
    for bad in ["ab", 5]:
        yield f"character {bad!r}", lambda: wcwidth.wcwidth(bad), lambda: port.wcwidth(bad)
    yield "empty character", lambda: wcwidth.wcwidth(""), lambda: port.wcwidth("")


def benches():
    line = "\u30b3\u30f3\u30cb\u30c1\u30cf caf\u00e9 \u2764\ufe0f \U0001f468\u200d\U0001f469 "
    lines = [f"{line} {i}" for i in range(500)]
    long = line * 500
    chars = (line * 60)[:1000]
    yield "500 mixed lines, one call each", lambda: [wcwidth.wcswidth(t) for t in lines], lambda: [port.wcswidth(t) for t in lines]
    yield "One text of 10,000 characters", lambda: wcwidth.wcswidth(long), lambda: port.wcswidth(long)
    yield "1,000 single characters", lambda: [wcwidth.wcwidth(c) for c in chars], lambda: [port.wcwidth(c) for c in chars]
