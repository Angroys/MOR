import random

import hyphenate
import mor_ffi

port = mor_ffi.load("hyphenate")

LIBRARY = {
    "topic": "nlp",
    "purpose": "Hyphenation of English words",
    "license": "Public domain",
    "url": "https://github.com/jfinkels/hyphenate",
    "covers": "`hyphenate_word` with the English patterns and exceptions, and `Hyphenator` for your own",
    "limits": "Patterns of your own can only have the letters a to z, dots and digits, and exceptions only a to z and "
              "hyphens.",
}
WORDS = """hyphenation project projects table present presents associate associates declination obligatory philanthropic
reciprocity recognizance reformation retribution algorithm computer programming university international characteristic
responsibility extraordinary telecommunications anesthesiologist internationalization beautiful wonderful experience
development environment communication administration organization understanding relationship Manchester WASHINGTON o'clock
well-known antidisestablishmentarianism supercalifragilistic Donaudampfschiff café naïveté official İstanbul straße
record declination every little house people because through another different something important children mountain
example sentence language hyphenate dictionary pattern exceptional weight points letters algorithmic computation""".split()


def cases():
    rng = random.Random(1)
    words = ["", "a", "four", "table", "TABLE", "Present", "-----", ".....", "a.b.c.d", "\U0001f600" * 6, "\ud800bcdefgh", "12345", "hello world",
             "table\n", "x" * 300, "tableİ"] + WORDS + [w.upper() for w in WORDS]
    for _ in range(1200):
        a, b = rng.sample(WORDS, 2)
        words.append(a[:rng.randrange(1, 9)] + b[-rng.randrange(1, 9):])
    words += ["".join(rng.choice("aeioutnrslcdmhpgbyfvkwéx.") for _ in range(rng.randrange(1, 16))) for _ in range(1200)]
    for w in words:
        yield f"word {w!r}", lambda: hyphenate.hyphenate_word(w), lambda: port.hyphenate_word(w)
    for i in range(60):
        patterns = " ".join("".join(rng.choice("abc.12345") for _ in range(rng.randrange(1, 7))) for _ in range(rng.randrange(0, 30)))
        exceptions = " ".join("".join(rng.choice("abc-") for _ in range(rng.randrange(4, 9))) for _ in range(rng.randrange(0, 20)))
        tests = ["".join(rng.choice("abcABC.é") for _ in range(rng.randrange(4, 9))) for _ in range(30)]
        tests += exceptions.replace("-", "").split()
        yield (f"own patterns {i}", lambda: [hyphenate.Hyphenator(patterns, exceptions).hyphenate_word(w) for w in tests],
               lambda: [port.Hyphenator(patterns, exceptions).hyphenate_word(w) for w in tests])
    for patterns, exceptions in [("", ""), ("a1b\tb2c\n", "abc-de"), ("a12b b13c", ""), ("é1a", ""), ("a1_b", ""), ("a-b", ""),
                                 ("a1b", "AB-cde"), ("a1b", "ab--cde -abcde abcdef-")]:
        yield (f"patterns {patterns!r} {exceptions!r}",
               lambda: [hyphenate.Hyphenator(patterns, exceptions).hyphenate_word(w) for w in ["abcde", "aabbcc", "abcdef"]],
               lambda: [port.Hyphenator(patterns, exceptions).hyphenate_word(w) for w in ["abcde", "aabbcc", "abcdef"]])


def benches():
    rng = random.Random(2)
    words = [rng.choice(WORDS[:70])[:rng.randrange(5, 20)] + rng.choice(["", "s", "ed", "ing", "er", "ly", "ness"]) for _ in range(500)]
    long = [w for w in WORDS if len(w) > 11]
    data = (mor_ffi.HERE / "hyphenate" / "patterns.txt").read_text().split("=")
    yield "Hyphenate 500 words", lambda: [hyphenate.hyphenate_word(w) for w in words], lambda: [port.hyphenate_word(w) for w in words]
    yield (f"Hyphenate {len(long)} long words", lambda: [hyphenate.hyphenate_word(w) for w in long],
           lambda: [port.hyphenate_word(w) for w in long])
    yield ("Load the English patterns", lambda: hyphenate.Hyphenator(*data).hyphenate_word("example"),
           lambda: port.Hyphenator(*data).hyphenate_word("example"))
