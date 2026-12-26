import random

import mor_ffi
import pyphen

port = mor_ffi.load("pyphen")
original_en, port_en = pyphen.Pyphen(lang="en_US"), port.Pyphen(lang="en_US")

LIBRARY = {
    "topic": "text",
    "purpose": "Hyphenation",
    "license": "GPL-2.0-or-later, LGPL-2.1-or-later or MPL-1.1",
    "url": "https://github.com/Kozea/Pyphen",
    "covers": "`Pyphen` with `positions`, `iterate`, `wrap` and `inserted`",
    "limits": "Includes the American English patterns. Other dictionaries work from a file, except those that change the "
              "spelling at a hyphen, such as Hungarian. The original remembers words, so a repeated word costs it little.",
}
WORDS = """hyphenation lettergrepen algorithm project table present record associate declination philanthropic example computer
programming university international characteristic responsibility extraordinary telecommunications anesthesiologist internationalization
beautiful wonderful experience development environment communication administration organization understanding relationship
Manchester WASHINGTON o'clock well-known a ab abc antidisestablishmentarianism supercalifragilistic Donaudampfschiff caf\u00e9 na\u00efvet\u00e9
off\ufb01cial \u0130stanbul stra\u00dfe""".split()


def refuses(module):
    try:
        module.Pyphen(filename="none.dic")
    except FileNotFoundError:
        return True
    return False


def cases():
    rng = random.Random(1)
    words = ["", "-", ".", "\U0001f600"] + WORDS
    for _ in range(800):
        parts = rng.sample(WORDS, 2)
        words.append(parts[0][:rng.randrange(1, 9)] + parts[1][-rng.randrange(1, 9):])
    words += ["".join(rng.choice("aeioutnrslcdmhpgbyfvkw") for _ in range(rng.randrange(1, 14))) for _ in range(800)]
    for w in words:
        yield f"positions {w}", lambda: list(map(int, original_en.positions(w))), lambda: port_en.positions(w)
        yield f"inserted {w}", lambda: original_en.inserted(w), lambda: port_en.inserted(w)
        yield f"inserted sign {w}", lambda: original_en.inserted(w, "\u00ad"), lambda: port_en.inserted(w, "\u00ad")
        yield f"iterate {w}", lambda: list(original_en(w)), lambda: list(port_en(w))
        width = rng.randrange(1, 12)
        yield f"wrap {w} {width}", lambda: original_en.wrap(w, width), lambda: port_en.wrap(w, width)
    for left, right in [(0, 0), (1, 1), (4, 3), (-3, -3)]:
        a, b = pyphen.Pyphen(lang="en_US", left=left, right=right), port.Pyphen(lang="en_US", left=left, right=right)
        for w in WORDS:
            yield f"margins {left} {right} {w}", lambda: list(map(int, a.positions(w))), lambda: b.positions(w)
    for lang in ["de_DE", "fr", "ru_RU", "nl_NL", "hu_HU", "cs_CZ"]:
        path = pyphen.LANGUAGES[lang]
        for w in WORDS[:8] + ["Silbentrennung", "\u0431\u0438\u0431\u043b\u0438\u043e\u0442\u0435\u043a\u0430", "\u010desk\u00fd"]:
            yield (f"file {lang} {w}", lambda: pyphen.Pyphen(filename=path).inserted(w),
                   lambda: port.Pyphen(filename=path).inserted(w))
    yield "no such file", lambda: refuses(pyphen), lambda: refuses(port)


def benches():
    rng = random.Random(2)
    words = ["".join(rng.sample(WORDS[:30], 1))[:rng.randrange(5, 20)] + rng.choice(["s", "ed", "ing", "er", "ly", "ness"])
             for _ in range(500)]

    def fresh():
        original_en.hd.cache.clear()
        return [original_en.inserted(w) for w in words]

    yield "Hyphenate 500 words, seen for the first time", fresh, lambda: [port_en.inserted(w) for w in words]
    yield ("The same words again", lambda: [original_en.inserted(w) for w in words], lambda: [port_en.inserted(w) for w in words])
    yield ("Load the dictionary", lambda: pyphen.Pyphen(lang="en_US", cache=False).inserted("example"),
           lambda: port.Pyphen(lang="en_US", cache=False).inserted("example"))
