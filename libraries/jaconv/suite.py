import random

import jaconv
import mor_ffi

port = mor_ffi.load("jaconv")

LIBRARY = {
    "topic": "text",
    "purpose": "Hiragana, katakana, half-width and full-width Japanese text",
    "license": "MIT",
    "url": "https://github.com/ikegami-yukino/jaconv",
    "covers": "`hira2kata`, `hira2hkata`, `kata2hira`, `h2z`, `z2h`, `enlarge_smallkana`, `kana2alphabet`, `kata2alphabet`",
    "limits": "No `normalize`, `alphabet2kana` or `hiragana2julius`. The gain of the plain conversions is small, because "
              "the original uses Python's fast `str.translate`.",
}
ONE = ["hira2kata", "hira2hkata", "kata2hira", "enlarge_smallkana"]


def cases():
    rng = random.Random(1)
    kana = [chr(c) for r in [(0x3000, 0x3100), (0xFF00, 0xFFF0), (0x20, 0x7F)] for c in range(*r)]
    hira = [chr(c) for c in range(0x3041, 0x3097)] + list("\u3063\u3063\u3063\u3083\u3085\u3087\u3083\u3085\u30fc\u301ca ")
    half = [chr(c) for c in range(0xFF66, 0xFFA0)] + ["\uff9e", "\uff9f"] * 9
    texts = ["", "\u3063", "\u3063\u3063", "\u3042\u3063", "\u3063\u304b", "\u3042\u3063\u3063\u304b", "\u3042\u3063\U0001f600",
             "\u3063\u3063\u3063", "\u3042\u3063\u3063", "\u6f22\u5b57 kana \u30ab\u30ca", "\udc00"] + kana
    texts += ["".join(rng.choice(pool) for _ in range(rng.randrange(1, 12))) for _ in range(500) for pool in (kana, hira, half)]
    for t in texts:
        name = ascii(t)
        for f in ONE + ["kana2alphabet", "kata2alphabet"]:
            yield f"{f} {name}", lambda: getattr(jaconv, f)(t), lambda: getattr(port, f)(t)
        flags = {k: rng.random() < 0.5 for k in ["kana", "ascii", "digit"]}
        for f in ["h2z", "z2h"]:
            yield f"{f} {name}", lambda: getattr(jaconv, f)(t), lambda: getattr(port, f)(t)
            yield f"{f} {name} {flags}", lambda: getattr(jaconv, f)(t, **flags), lambda: getattr(port, f)(t, **flags)
        skip = "".join(rng.choice(t) for _ in range(rng.randrange(1, 3))) if t else "x"
        for f in ONE + ["h2z", "z2h"]:
            yield f"{f} {name} ignore {ascii(skip)}", lambda: getattr(jaconv, f)(t, skip), lambda: getattr(port, f)(t, skip)


def benches():
    text = "\u5df4\u30de\u30df\u306f\u3001\u30c6\u30a3\u30ed\u30fb\u30d5\u30a3\u30ca\u30fc\u30ec\u3092\u3046\u3063\u305f\u3002" * 200
    kana = "\u3058\u3083\u3071\u3093\u306e\u307e\u3063\u3061\u3083\u304c\u3059\u304d\u3067\u3059" * 100
    half = jaconv.z2h(text)
    yield "Katakana to hiragana, 3,600 characters", lambda: jaconv.kata2hira(text), lambda: port.kata2hira(text)
    yield "Half-width to full-width kana", lambda: jaconv.h2z(half), lambda: port.h2z(half)
    yield "Kana to letters, 1,500 characters", lambda: jaconv.kana2alphabet(kana), lambda: port.kana2alphabet(kana)
    yield "One short word to katakana", lambda: jaconv.hira2kata("\u3068\u3082\u3048"), lambda: port.hira2kata("\u3068\u3082\u3048")
