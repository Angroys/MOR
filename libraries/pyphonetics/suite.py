import random

import mor_ffi
import pyphonetics

port = mor_ffi.load("pyphonetics")

LIBRARY = {
    "topic": "text",
    "purpose": "Soundex, Metaphone and four more codes for words that sound alike",
    "license": "MIT",
    "url": "https://github.com/Lilykos/pyphonetics",
    "covers": "`Soundex`, `RefinedSoundex`, `FuzzySoundex`, `Metaphone`, `MatchingRatingApproach` and `Lein`, with "
              "`phonetics`, `sounds_like` and `distance`",
    "limits": "ASCII words only, because the original turns other letters into ASCII with a separate library.",
}
CLASSES = ["Soundex", "Metaphone", "MatchingRatingApproach", "FuzzySoundex", "Lein", "RefinedSoundex"]
WORDS = """Rupert Robert Ashcraft Tymczak Pfister Honeyman discrimination assign assist Christen Christina Kristen Smith Smyth
Schmidt Dubose Hoare Claire Aebersold Gnome Knight Pneumonia Wright Xavier Whistle Thumb Schedule Thought Catch Shoe Special
Nation Vision Scissors Quick Bridge Dodge Ghost Night Signed Sign Egg Phone Oh Ahmed Way Yellow Zebra Violet Czar Tsar Hurt
Grandt Church Bernhardt MacDonald McGregor Instant Pfizer Patio Asiatic Pitch Hwang Ngo Dg gigi gg ggi hh Ah a b I W Hy""".split()


def cases():
    rng = random.Random(1)
    words = WORDS + ["", "1", "a1", "O'Neil", "Smith-Jones", "van der Berg", "x y z", "3 a", "\n", "a\n", "HWY", "-", "0ab", "A" * 300, "gh" * 100]
    pieces = "a e i o u y b c d f g h j k l m n p q r s t v w x z ch sch gh gn ck ph th rdt nt tia dg mb ll A C".split() + [" ", "-", "1", "'"]
    words += ["".join(rng.choice(pieces) for _ in range(rng.randrange(1, 8))) for _ in range(900)]
    for name in CLASSES:
        a, b = getattr(pyphonetics, name)(), getattr(port, name)()
        for w in words:
            yield f"{name} {w[:30]!r}", lambda: a.phonetics(w), lambda: b.phonetics(w)
        for _ in range(150):
            v, w = rng.choice(words), rng.choice(words)
            yield f"{name} like {v[:20]!r} {w[:20]!r}", lambda: a.sounds_like(v, w), lambda: b.sounds_like(v, w)
            for metric in ("levenshtein", "hamming"):
                yield (f"{name} {metric} {v[:20]!r} {w[:20]!r}", lambda: a.distance(v, w, metric),
                       lambda: b.distance(v, w, metric))
        for bad in (None, 5, b"a"):
            yield f"{name} {bad}", lambda: a.phonetics(bad), lambda: b.phonetics(bad)
        yield f"{name} metric", lambda: a.distance("a", "b", "x"), lambda: b.distance("a", "b", "x")
        yield f"{name} accents", lambda: a.phonetics("Caf\u00e9"), lambda: b.phonetics("Caf\u00e9")


def benches():
    names = [n for n in WORDS if len(n) > 3]
    for name, label in [("Soundex", "Soundex"), ("Metaphone", "Metaphone"), ("FuzzySoundex", "Fuzzy Soundex")]:
        a, b = getattr(pyphonetics, name)(), getattr(port, name)()
        yield (f"{label} of {len(names)} names", lambda: [a.phonetics(w) for w in names],
               lambda: [b.phonetics(w) for w in names])
    a, b = pyphonetics.Soundex(), port.Soundex()
    yield (f"Soundex distance of {len(names) - 1} pairs", lambda: [a.distance(v, w) for v, w in zip(names, names[1:])],
           lambda: [b.distance(v, w) for v, w in zip(names, names[1:])])
