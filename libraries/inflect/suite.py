import random

import inflect
import mor_ffi

port = mor_ffi.load("inflect").engine()
original = inflect.engine()

LIBRARY = {
    "topic": "text",
    "purpose": "Numbers in words, ordinals, and \"a\" or \"an\"",
    "license": "MIT",
    "url": "https://github.com/jaraco/inflect",
    "covers": "`number_to_words` (also with `andword`), `ordinal`, `a` and `an`",
    "limits": "**No plurals**, which are the largest part of the library. ASCII text only. `number_to_words` takes no "
              "option but `andword`. The original checks the types of all arguments on each call, which is part of the gap.",
}
WORDS = """cat apple hour houri heir honest honor honour hono euler egg ewe eulogy one once onetime oneself unit uniform unimportant
unanimous unabomber uninteresting unimodal university unicorn undo ukrainian ubiquitous ucla user usa UN UNESCO UK UKR US U.S.
mpeg MPEG FBI FJORD FLAT FRED FAQ HTML HYMN LED LYNX MRI MNEMONIC MY NATO NYLON RAF RHINO RYE RYOT RYX SQUID SQL SCUBA STASIS
SWOT X-ray XYLEM XYLOPHONE x-th n-th nth bth 8-th a b h u y an A AN yellow yttrium ytterbium yclept ypsilon yeti year Yggdrasil
f. h-bomb m- s.o.s 7 11 1st -5 'hello the an apple""".split()


def cases():
    rng = random.Random(1)
    numbers = [*range(0, 130), 200, 999, 1000, 1001, 1010, 1100, 10**6, 10**6 + 1, 10**6 + 1000, 10**9 + 10**6 + 21, 10**35,
               10**36 - 1, 10**36, -1, -1234, 0.5, 3.14, -2.0, 1e20, 1.5e-7, "1.", "0012", "+7", "1st", "22nd", "-103rd", "120th",
               "1000000th", "abc", "", "1,000", ".5", "1.2.3", "0", "00", float("nan"), "th"]
    numbers += [rng.randrange(10 ** rng.randrange(1, 37)) for _ in range(500)]
    numbers += [round(rng.uniform(-10000, 10000), rng.randrange(1, 7)) for _ in range(200)]
    numbers += [f"{rng.randrange(10 ** rng.randrange(1, 9))}th" for _ in range(100)]
    for n in numbers:
        yield f"words {n!r}", lambda: original.number_to_words(n), lambda: port.number_to_words(n)
        yield f"words without and {n!r}", lambda: original.number_to_words(n, andword=""), lambda: port.number_to_words(
            n, andword="")
        yield f"ordinal {n!r}", lambda: original.ordinal(n), lambda: port.ordinal(n)
    yield "andword plus", lambda: original.number_to_words(1101, andword="plus"), lambda: port.number_to_words(1101, andword="plus")
    for w in ["one", "two", "twenty", "forty-two", "five", "eight", "nine", "twelve", "hundred", "someone", "x", ""]:
        yield f"ordinal {w}", lambda: original.ordinal(w), lambda: port.ordinal(w)
    texts = WORDS + [w.lower() for w in WORDS] + [w.upper() for w in WORDS] + [w.capitalize() for w in WORDS]
    texts += [f"{p}{w}{s}" for w in WORDS for p, s in [(" ", " "), ("a ", ""), ("an  ", " x "), ("\tA ", "!"), ("the ", "")]]
    texts += ["", " ", "a  ", " an ", "a a", "a an apple", "caf\u00e9"]
    texts += ["".join(rng.choice("aeiouyhnmkXUSFHLMNRYQTE-. t") for _ in range(rng.randrange(1, 7))) for _ in range(3000)]
    for t in texts:
        yield f"a {t!r}", lambda: original.a(t), lambda: port.a(t)


def benches():
    rng = random.Random(2)
    numbers = [rng.randrange(10**9) for _ in range(200)]
    words = WORDS[:100]
    yield ("200 numbers below a billion in words", lambda: [original.number_to_words(n) for n in numbers],
           lambda: [port.number_to_words(n) for n in numbers])
    yield "\"a\" or \"an\" for 100 words", lambda: [original.a(w) for w in words], lambda: [port.a(w) for w in words]
    yield ("200 ordinals such as 21st", lambda: [original.ordinal(n) for n in numbers],
           lambda: [port.ordinal(n) for n in numbers])
