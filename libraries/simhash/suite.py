import random

import mor_ffi
import simhash

port = mor_ffi.load("simhash")

LIBRARY = {
    "topic": "text",
    "purpose": "Fingerprints that show which texts are nearly the same",
    "license": "MIT",
    "url": "https://github.com/1e0ng/simhash",
    "covers": "`Simhash` of a text, of a list of features or of features with weights, with 8 to 128 bits, and `distance`",
    "limits": "No `SimhashIndex`, no other pattern (`reg`) or `hashfunc`, and only whole weights from 0 to 2^32 - 1. It refuses "
              "letters newer than Unicode 14 and the few texts where the lower case of a Greek capital sigma is unclear.",
    "compiled": True,
}

WORDS = ("the quick brown fox jumps over lazy dog with a little help from friends and some data about Straße ÉCOLE naïve "
         "Привет МИР 你好 世界 こんにちは 안녕하세요 مرحبا بالعالم नमस्ते दुनिया ΛΟΓΟΣ ΣΟΦΙΑ İstanbul x_y 42 ½ ² Ⅷ e\u0301 😀 ภาษาไทย").split()


def words(rng, n):
    return " ".join(rng.choice(WORDS) + rng.choice(["", "", "", ",", ".", "!", "\n"]) for _ in range(n))


def cases():
    rng = random.Random(1)
    texts = ["", " ", "a", "abc", "abcd", "abcde", "ABCDE", "How are you? I AM fine. Thanks. And you?", "你好　世界！　　呼噜。", "a" * 300,
             "ΑΣ", "ΑΣ.", "Σ", "ΑΣΑ", "Α Σ Α", "ΑΣ.Α", "1Σ", "a\ud800b", "\0", "a\u200db", "_" * 9]
    texts += [words(rng, rng.randrange(1, 60)) for _ in range(100)]
    texts += ["".join(chr(rng.choice([rng.randrange(0x20, 0x250), rng.randrange(0x370, 0x1200), rng.randrange(0x3000, 0xd800),
                                      rng.randrange(0x10000, 0x10400)])) for _ in range(rng.randrange(1, 12))) for _ in range(150)]
    for text in texts:
        f = rng.choice([64, 64, 64, 8, 32, 128])
        yield f"text {f} {text[:20]!r}", lambda: simhash.Simhash(text, f).value, lambda: port.Simhash(text, f).value
    lists = [[], {}, (), ["a"], ["a", "a", "b"], [("a", 0)], [("a", 3), "b", "c"], {"a": 300, "b": 299}, ["aaa", "bbb"], [("a", 60), "b"],
             [("a", True), ("b", 2)], [3], [("a", 1, 2)], [None], [("a", 2.5), "b"], [("a", -1), "b"], b"ab", b""]
    for _ in range(100):
        names = [rng.choice(WORDS) + str(rng.randrange(100)) for _ in range(rng.randrange(1, 30))]
        lists.append(rng.choice([names, {n: rng.randrange(0, 90) for n in names}, [(n, rng.randrange(1, 9)) for n in names]]))
    for features in lists:
        yield (f"features {str(features)[:30]}", lambda: simhash.Simhash(features).value, lambda: port.Simhash(features).value)
    for value, f in [("a", 12), ("a", 136), ("a", 0), (["a"], 136), (None, 64), (1.5, 64), (77, 64), (2**100, 128), (True, 64)]:
        yield f"{value!r} {f}", lambda: simhash.Simhash(value, f).value, lambda: port.Simhash(value, f).value
    for _ in range(60):
        f = rng.choice([64, 64, 128, 256, 32])
        a, b = rng.getrandbits(f + 3), rng.getrandbits(f)
        yield (f"distance {f}", lambda: simhash.Simhash(a, f).distance(simhash.Simhash(b, f)),
               lambda: port.Simhash(a, f).distance(port.Simhash(b, f)))
    yield ("distance of two sizes", lambda: simhash.Simhash(1, 64).distance(simhash.Simhash(1, 32)),
           lambda: port.Simhash(1, 64).distance(port.Simhash(1, 32)))


def benches():
    rng = random.Random(2)
    english = WORDS[:18]
    pages = [" ".join(rng.choice(english) for _ in range(200)) for _ in range(10)]
    mixed = words(rng, 2000)
    tokens = [[rng.choice(WORDS) + str(rng.randrange(500)) for _ in range(150)] for _ in range(10)]
    values = [rng.getrandbits(64) for _ in range(400)]
    old, new = [simhash.Simhash(v) for v in values], [port.Simhash(v) for v in values]
    yield ("Fingerprint 10 texts of 200 words", lambda: [simhash.Simhash(p).value for p in pages],
           lambda: [port.Simhash(p).value for p in pages])
    yield "Fingerprint a text of 2000 words in many scripts", lambda: simhash.Simhash(mixed).value, lambda: port.Simhash(mixed).value
    yield ("Fingerprint 10 lists of 150 features", lambda: [simhash.Simhash(t).value for t in tokens],
           lambda: [port.Simhash(t).value for t in tokens])
    yield ("Compare 399 pairs of fingerprints", lambda: [a.distance(b) for a, b in zip(old, old[1:])],
           lambda: [a.distance(b) for a, b in zip(new, new[1:])])
