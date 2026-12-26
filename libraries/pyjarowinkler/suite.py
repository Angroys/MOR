import random

import mor_ffi
from pyjarowinkler import distance

port = mor_ffi.load("pyjarowinkler")

LIBRARY = {
    "topic": "text",
    "purpose": "Jaro and Jaro-Winkler similarity of two texts",
    "license": "Apache-2.0",
    "url": "https://github.com/nap/jaro-winkler-distance",
    "covers": "`get_jaro_similarity`, `get_jaro_distance`, `get_jaro_winkler_similarity` and "
              "`get_jaro_winkler_distance`, with `scaling`, `decimals`, `norm_case` and `norm_utf8`",
    "limits": "`norm_ambiguous` is not covered. Case folding and NFC for `norm_case` and `norm_utf8` are Python's own.",
}
NAMES = ["get_jaro_similarity", "get_jaro_distance", "get_jaro_winkler_similarity", "get_jaro_winkler_distance"]
WORDS = """martha marhta dixon dicksonx dwayne duane jones johnson abroms abrams hardin martinez itman smith schmidt
jeraldine geraldine michelle michael julies julius tanya tonya sean susan jon john jan""".split()


def cases():
    rng = random.Random(1)
    pairs = [("", ""), ("", "a"), ("a", "a"), ("a", "b"), (" a ", "a"), ("hello", "haloa"), ("caf\u00e9", "cafe"),
             ("\U0001f600\U0001f601", "\U0001f601\U0001f600"), ("\ud800a", "a\ud800"), ("aaaaaaaa", "aaaa"), ("ab" * 40, "ba" * 40),
             ("Barack Obama", "Obama Barack"), ("Stra\u00dfe", "STRASSE"), ("\u00e9t\u00e9", "e\u0301te\u0301"), ("a" * 3000, "a" * 2999 + "b")]
    pairs += [(rng.choice(WORDS), rng.choice(WORDS)) for _ in range(60)]
    for letters in ["ab", "abcdeABC ", "aeiou\u00e9\u00fc\u4e2d\u6587\U0001f600"]:
        for longest in (6, 20, 150):
            pairs += [("".join(rng.choice(letters) for _ in range(rng.randrange(longest))),
                       "".join(rng.choice(letters) for _ in range(rng.randrange(longest)))) for _ in range(20)]
    for a, b in pairs:
        for name in NAMES:
            for options in [{"decimals": 15}, {"norm_case": True, "norm_utf8": True, "decimals": 4}]:
                yield (f"{name} {a[:20]!r} {b[:20]!r} {options}", lambda: getattr(distance, name)(a, b, **options),
                       lambda: getattr(port, name)(a, b, **options))
        yield f"plain {a[:20]!r} {b[:20]!r}", lambda: distance.get_jaro_similarity(a, b), lambda: port.get_jaro_similarity(a, b)
        s = rng.uniform(0, 0.25)
        yield (f"scaling {s} {a[:20]!r} {b[:20]!r}", lambda: distance.get_jaro_winkler_similarity(a, b, s, 16),
               lambda: port.get_jaro_winkler_similarity(a, b, s, 16))
    for bad in [(1, "a"), ("a", None), (b"a", "a")]:
        yield f"bad {bad}", lambda: distance.get_jaro_similarity(*bad), lambda: port.get_jaro_similarity(*bad)
    for s in (0.3, -0.1, "x"):
        yield (f"bad scaling {s}", lambda: distance.get_jaro_winkler_distance("a", "b", s),
               lambda: port.get_jaro_winkler_distance("a", "b", s))
    yield ("ambiguous", lambda: distance.get_jaro_similarity("a", "\u0430", norm_ambiguous=True),
           lambda: port.get_jaro_similarity("a", "\u0430", norm_ambiguous=True))


def benches():
    rng = random.Random(2)
    pairs = [(a, b) for a in WORDS[:20] for b in WORDS]
    text = "the quick brown fox jumps over the lazy dog and runs into the forest ".split()
    lines = [" ".join(rng.choice(text) for _ in range(20)) for _ in range(40)]
    yield (f"Compare {len(pairs)} pairs of names", lambda: [distance.get_jaro_winkler_similarity(a, b) for a, b in pairs],
           lambda: [port.get_jaro_winkler_similarity(a, b) for a, b in pairs])
    yield ("Compare 39 pairs of sentences of 100 letters", lambda: [distance.get_jaro_similarity(a, b) for a, b in zip(lines, lines[1:])],
           lambda: [port.get_jaro_similarity(a, b) for a, b in zip(lines, lines[1:])])
