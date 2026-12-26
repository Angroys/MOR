import random

import jellyfish
import mor_ffi

port = mor_ffi.load("jellyfish")

LIBRARY = {
    "topic": "text",
    "purpose": "Text distances and phonetic codes",
    "license": "MIT",
    "url": "https://codeberg.org/jpt/jellyfish",
    "covers": "Levenshtein, Damerau-Levenshtein, Hamming, Jaro and Jaro-Winkler, Soundex, NYSIIS, Metaphone and match rating",
    "limits": "No `jaccard_similarity`. The distances take Latin, Greek and Cyrillic letters, the phonetic codes ASCII. "
              "The original is compiled Rust.",
    "compiled": True,
}
PAIRS = ["levenshtein_distance", "damerau_levenshtein_distance", "hamming_distance", "jaro_similarity", "jaro_winkler_similarity"]
CODES = ["soundex", "nysiis", "metaphone", "match_rating_codex"]
NAMES = """Washington Lee Gutierrez Pfister Jackson Tymczak VanDeusen Ashcraft Schmidt Schneider Knuth MacDonald Kowalski Philips
Pfeiffer Bridge Judge Thumb Dumb Climb Night Gnome Sign Signed Science Church Cello Chianti Nation Vision Match Catch Whale Xenon
Xiao Wright Aeon Box Rhythm Yellow Quick Zebra Queen Evening Steve Worthy Ogata montgomery Costales Tu martincevic Catherine Kathryn
Bryne Boern Smith Smyth Bree Marie Brandt Hart Bond Hand schenk hugh laugh Ghost aghast Exam mrs Kk ss K S A AY""".split()


def cases():
    rng = random.Random(1)
    pairs = [("", ""), ("", "a"), ("abc", ""), ("a", "a"), ("ab", "ba"), ("ca", "abc"), ("dixon", "dicksonx"), ("e\u0301", "\u00e9"),
             ("\r\n", "\n"), ("\u041c\u043e\u0441\u043a\u0432\u0430", "\u043c\u043e\u0441\u0442"), ("\U0001f600", "a"), ("x" * 90, "xy" * 40)]
    for alphabet in ["ab", "abcde", "abc\u00e9\u03b1 "]:
        pairs += [["".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 14))) for _ in range(2)] for _ in range(500)]
    pairs += [rng.sample(NAMES, 2) for _ in range(300)]
    for a, b in pairs:
        for f in PAIRS:
            yield f"{f} {a!r} {b!r}", lambda: getattr(jellyfish, f)(a, b), lambda: getattr(port, f)(a, b)
        yield (f"long tolerance {a!r} {b!r}", lambda: jellyfish.jaro_winkler_similarity(a, b, True),
               lambda: port.jaro_winkler_similarity(a, b, True))
        if a.isascii() and b.isascii():
            yield (f"rating of invalid text {a!r}", lambda: jellyfish.match_rating_comparison(a + "1", b),
                   lambda: port.match_rating_comparison(a + "1", b))
            yield (f"rating {a!r} {b!r}", lambda: jellyfish.match_rating_comparison(a, b),
                   lambda: port.match_rating_comparison(a, b))
    words = NAMES + [n.lower() for n in NAMES] + ["", " ", "a b", "Mc Donald", "O'Neill", "x2", "\u00c9mile"]
    words += ["".join(rng.choice("abcdeghiknmopqrstuvwxyzafpsch ") for _ in range(rng.randrange(1, 10))) for _ in range(3000)]
    for w in words:
        for f in CODES:
            yield f"{f} {w!r}", lambda: getattr(jellyfish, f)(w), lambda: getattr(port, f)(w)


def benches():
    pairs = list(zip(NAMES, NAMES[1:])) * 5
    long = ("the quick brown fox jumps over the lazy dog " * 12, "a quick brown dog jumps over the lazy fox " * 12)
    yield (f"Levenshtein for {len(pairs)} pairs of names", lambda: [jellyfish.levenshtein_distance(a, b) for a, b in pairs],
           lambda: [port.levenshtein_distance(a, b) for a, b in pairs])
    yield (f"Jaro-Winkler for {len(pairs)} pairs of names", lambda: [jellyfish.jaro_winkler_similarity(a, b) for a, b in pairs],
           lambda: [port.jaro_winkler_similarity(a, b) for a, b in pairs])
    yield (f"Metaphone for {len(NAMES)} names", lambda: [jellyfish.metaphone(n) for n in NAMES],
           lambda: [port.metaphone(n) for n in NAMES])
    yield ("Levenshtein for two texts of 500 characters", lambda: jellyfish.levenshtein_distance(*long),
           lambda: port.levenshtein_distance(*long))
