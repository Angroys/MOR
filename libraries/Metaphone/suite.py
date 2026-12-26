import random

import metaphone
import mor_ffi

port = mor_ffi.load("Metaphone")

LIBRARY = {
    "topic": "text",
    "purpose": "Double Metaphone codes, which are the same for words that sound alike",
    "license": "BSD-3-Clause",
    "url": "https://github.com/oubiwann/metaphone",
    "covers": "`doublemetaphone` and its short name `dm`, for text and UTF-8 bytes",
    "limits": "The classes `DoubleMetaphone` and `Word` are not there. Accents are removed with Python's own `unicodedata`.",
}
WORDS = """aubrey richard cambrillo otto maurice auto maisey catherine geoff Chile laugh through though thumb Thomas knee
gnome pneumonia wrack psalm Xavier XHTML caesar chianti michael chorus character architect orchestra orchid tichner
wachtler wechsler McLaughlin McClellan bacher macher bacchus bellocchio accident accede succeed bacci bertucci czerny
filipowicz focaccia edge edgar ghislane ghiradelli hugh bough broughton cough gough rough tough cagney tagliaro gerald
danger ranger manger biaggi van gogh von geller schlegel jose san jacinto Yankelovich Jankelowicz bajador raj ajdar
cabrillo gallegos dumb thumber campbell raspberry rogier hochmeier island isle carlisle carlysle sugar sholz sheim
session asia smith schmidt snider schneider szabo school schooner schermerhorn schenker resnais artois nation tch thames
matthew arnow arnoff filipowitz breaux beau zhao pizza mozzarella watkins whisky wasserman vasserman uomo womo jj
Jose Joseph Hajj WICZ AGGI OGGI TTH DGI XX XC QQ SCI SCE""".split()


def cases():
    rng = random.Random(1)
    texts = ["", " ", "a", "-", "d-g", "O'Brien", "Smith-Jones", "van der berg", "VON CH", "San Juan jose", "jose ", "jose a",
             "mac caffrey", "mac gregor", "mac quarrie", "\u00c7ay fran\u00e7ais", "M\u00fcller", "Stra\u00dfe", "\u0141\u00f3d\u017a", "\u4e2d\u6587",
             "a\u4e2db", "\ud800b", "12 monkeys", "g\u00e9rier ", "a\nb", "g" * 500, "Q", "rogier", "ager", "IGH", "aghgh"]
    texts += WORDS
    pieces = "A E I O U Y B C D F G H J K L M N P Q R S T V W X Z CH SCH GH GN CC CZ TH SH IER ACH UMB LL ILLA ALLE - '".split() + [" "]
    texts += ["".join(rng.choice(pieces) for _ in range(rng.randrange(1, 9))) for _ in range(4000)]
    texts += [" ".join(rng.choice(WORDS) for _ in range(3)) for _ in range(50)]
    for t in texts:
        yield f"{t[:30]!r}", lambda: metaphone.doublemetaphone(t), lambda: port.doublemetaphone(t)
    for t in [b"caf\xc3\xa9", b"caf\xe9", None, 5]:
        yield f"{t!r}", lambda: metaphone.dm(t), lambda: port.dm(t)


def benches():
    accents = ["M\u00fcller", "Fran\u00e7ois", "P\u00e9rez", "N\u00fa\u00f1ez", "Dvo\u0159\u00e1k", "S\u00f8rensen", "Garc\u00eda", "Bj\u00f6rk"] * 20
    text = " ".join(WORDS)
    yield (f"{len(WORDS)} names and words", lambda: [metaphone.doublemetaphone(w) for w in WORDS],
           lambda: [port.doublemetaphone(w) for w in WORDS])
    yield ("160 names with accents", lambda: [metaphone.doublemetaphone(w) for w in accents],
           lambda: [port.doublemetaphone(w) for w in accents])
    yield "A text of 1,100 letters at once", lambda: metaphone.doublemetaphone(text), lambda: port.doublemetaphone(text)
