import random

import mor_ffi
import snowballstemmer

original = snowballstemmer.stemmer("english")
port = mor_ffi.load("snowballstemmer").stemmer("english")

LIBRARY = {
    "topic": "text",
    "purpose": "Word stems for search",
    "license": "BSD-3-Clause",
    "url": "https://github.com/snowballstem/snowball",
    "covers": "The English stemmer: `stemWord` and `stemWords`",
    "limits": "English only, without the other languages of the library. Measured without the optional `PyStemmer` package, "
              "which is written in C.",
}
STARTS = """a be cat run hop hope fly dye die tie cry play enjoy say sky skis past pasta pastor organ organiz commun gener univers inter
later arsen emerg succ proc exc even cann inn earr herr out odd egg add ebb err bigg fall fizz controll nat ration ration comput
relat condit hesit digit conform radic differ analog vietnam oper feud decis hopeful callous formal sensit triplic form electr
good reviv allow infer airlin gyroscop adjust defens irrit replac adopt homolog activ effect bowdler prob ceas roll yell yy ayy
youth eye boy syzygy rhythm x box fix snow na\u00efve caf\u00e9 \u00fcber early only news howe bias atlas idly gently ugly singly andes
cosmos theology apolog psycholog geolog biolog log ag""".split()
ENDS = """ s es ed ing ingly edly eed eedly ies ied y ly li ally ily ize izer ization ational ation ator tional ence ance enci anci able
abli ible ibly ent entli ment ement ion sion tion er or ous ousli ousness ive iveness iviti ative ate icate iciti ical ful fulness
fulli ness less lessli lessly al alism aliti alize biliti ogi logi ogist logist ism iti ant e le l ll 's 's' ' ss us sses y's ying yed""".split()


def cases():
    words = [""] + STARTS + [s + e for s in STARTS for e in ENDS] + [s + e + f for s in STARTS[::9] for e in ENDS for f in ENDS]
    rng = random.Random(1)
    words += ["".join(rng.choice("aeiouybdglmnprstwxYi'e") for _ in range(rng.randrange(1, 11))) for _ in range(6000)]
    words += [w.upper() for w in STARTS] + ["Yes", "'tis", "''", "'" * 3, "'y", "a b", "\u6f22\u5b57s", "\U0001f600ing", "\u00e9" * 130]
    for w in words:
        yield repr(w), lambda: original.stemWord(w), lambda: port.stemWord(w)
    yield "a list", lambda: original.stemWords(words[:2000]), lambda: port.stemWords(words[:2000])
    yield "empty list", lambda: original.stemWords([]), lambda: port.stemWords([])


def benches():
    words = [s + e for s in STARTS for e in ENDS[::9]][:1000]
    yield f"Stem a list of {len(words)} words", lambda: original.stemWords(words), lambda: port.stemWords(words)
    yield (f"Stem {len(words)} words, one call each", lambda: [original.stemWord(w) for w in words],
           lambda: [port.stemWord(w) for w in words])
