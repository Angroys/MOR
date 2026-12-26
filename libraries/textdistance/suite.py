import random

import mor_ffi
import textdistance

port = mor_ffi.load("textdistance")

LIBRARY = {
    "topic": "text",
    "purpose": "Similarity of texts",
    "license": "MIT",
    "url": "https://github.com/life4/textdistance",
    "covers": "Jaccard, Sorensen-Dice, overlap, cosine, bag, longest common subsequence and substring, Ratcliff-Obershelp, "
              "Needleman-Wunsch, Smith-Waterman and Gotoh",
    "limits": "Two texts, compared by single characters. No q-grams, sets or own comparison functions. The edit distances "
              "and the compression methods are missing. From 200 characters on, the substring gain is mostly from a better method.",
}
NAMES = ["jaccard", "sorensen", "overlap", "cosine", "bag", "lcsseq", "lcsstr", "ratcliff_obershelp", "needleman_wunsch",
         "smith_waterman", "gotoh"]
METHODS = ["__call__", "distance", "similarity", "normalized_distance", "normalized_similarity"]


def cases():
    rng = random.Random(1)
    pairs = [("", ""), ("", "a"), ("ab", ""), ("a", "a"), ("test", "text"), ("nelson", "neilsen"), ("thisisatest", "testing123testing"),
             ("\u00e9t\u00e9", "ete"), ("\U0001f600a", "a\U0001f600")]
    for alphabet, longest in [("ab", 12), ("abcde", 14), ("abc\u00e9 \u6f22", 25)]:
        pairs += [["".join(rng.choice(alphabet) for _ in range(rng.randrange(0, longest))) for _ in range(2)] for _ in range(120)]
    pairs += [["".join(rng.choice("abcdefgh") for _ in range(rng.randrange(150, 260))) for _ in range(2)] for _ in range(6)]
    for a, b in pairs:
        for name in NAMES:
            for method in METHODS:
                yield (f"{name} {method} {a[:30]!r} {b[:30]!r}", lambda: getattr(getattr(textdistance, name), method)(a, b),
                       lambda: getattr(getattr(port, name), method)(a, b))
        gap, extend = rng.choice([0.5, 1, 1.7, 2.0]), rng.choice([0.1, 0.4, 1.0])
        for name in ["NeedlemanWunsch", "SmithWaterman"]:
            yield (f"{name} {gap} {a[:30]!r} {b[:30]!r}", lambda: getattr(textdistance, name)(gap_cost=gap)(a, b),
                   lambda: getattr(port, name)(gap_cost=gap)(a, b))
        yield (f"Gotoh {gap} {extend} {a[:30]!r} {b[:30]!r}", lambda: textdistance.Gotoh(gap, extend)(a, b),
               lambda: port.Gotoh(gap, extend)(a, b))
    yield "three texts", lambda: textdistance.jaccard("a", "b", "c"), lambda: port.jaccard("a", "b", "c")


def benches():
    rng = random.Random(2)
    words = ["".join(rng.choice("abcdefghij") for _ in range(rng.randrange(5, 12))) for _ in range(101)]
    pairs = list(zip(words, words[1:]))
    texts = [" ".join(words[:20]), " ".join(words[5:25])]
    for name, label in [("jaccard", "Jaccard for 100 pairs of words"), ("ratcliff_obershelp", "Ratcliff-Obershelp for 100 pairs"),
                        ("needleman_wunsch", "Needleman-Wunsch for 100 pairs")]:
        f, g = getattr(textdistance, name), getattr(port, name)
        yield label, lambda f=f: [f(a, b) for a, b in pairs], lambda g=g: [g(a, b) for a, b in pairs]
    yield ("Longest common subsequence of two texts of 170 characters", lambda: textdistance.lcsseq(*texts),
           lambda: port.lcsseq(*texts))
