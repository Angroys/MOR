import random

import mor_ffi
import syllapy

port = mor_ffi.load("syllapy")

LIBRARY = {
    "topic": "nlp",
    "purpose": "Counting the syllables of English words",
    "license": "MIT",
    "url": "https://github.com/mholtzscher/syllapy",
    "covers": "`count` with the known words of the original",
    "limits": "`WORD_DICT` can not be changed.",
}
TEXT = """When in the course of human events it becomes necessary for one people to dissolve the political bands which have
connected them with another and to assume among the powers of the earth the separate and equal station to which the Laws of
Nature and of Nature's God entitle them, a decent respect to the opinions of mankind requires that they should declare the
causes which impel them to the separation. The quick-witted blogger's well-known hyperparameters outperform state-of-the-art
baselines; nevertheless, e-mail deliverability remained unpredictable throughout twenty-one asynchronous evaluations.""".split()


def cases():
    rng = random.Random(1)
    known = list(syllapy.WORD_DICT)
    words = ["", " ", "-", "--", "a", "e", "le", "ale", "-e", "a-", "a--b", "a-.-b", "self-care", "Self - Care", "4th", "x2", "caf\u00e9", "\u0130le",
             "na\u00efve", "\u0663", "a\u0663", "\u00a0able\u2003", "able-\u00a0able", "\u212aelvin", "stra\u00dfe", "abc-\nable", "abc-able\nable",
             "abc\n-able", "able\n", "\nable-\nable", "able .", "able. ", "x" * 5000, "ae" * 5000, "\ud800le", "\U0001f600", "\x7fable\x7f",
             None, 5, b"able", "9" * 50, "queue", "a-b-c-d-e-f"] + TEXT
    words += known
    words += [w.upper() + "!" for w in rng.sample(known, 500)]
    for _ in range(2000):
        a, b = rng.sample(known, 2)
        words.append(rng.choice([a[:4] + b[-4:], a + "-" + b, a + "s", b + "le", "(" + a + ")", a + "-" + b + "-" + a[:3]]))
    words += ["".join(rng.choice("aeiouybcdlrstle-'. \n1E\u00e9") for _ in range(rng.randrange(1, 14))) for _ in range(3000)]
    for w in words:
        yield f"count {str(w)[:30]!r}", lambda: syllapy.count(w), lambda: port.count(w)


def benches():
    rng = random.Random(2)
    unknown = [w[:4] + v[-5:] for w, v in (rng.sample(list(syllapy.WORD_DICT), 2) for _ in range(500))]
    compound = ["self-care", "well-known", "state-of-the-art", "mother-in-law", "twenty-one", "quick-witted"] * 20
    yield f"Count the syllables of {len(TEXT)} words of a text", lambda: [syllapy.count(w) for w in TEXT], lambda: [port.count(w) for w in TEXT]
    yield "Count 500 words that are not in the list", lambda: [syllapy.count(w) for w in unknown], lambda: [port.count(w) for w in unknown]
    yield (f"Count {len(compound)} words with hyphens", lambda: [syllapy.count(w) for w in compound],
           lambda: [port.count(w) for w in compound])
