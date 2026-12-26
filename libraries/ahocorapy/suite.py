import random

import mor_ffi
from ahocorapy.keywordtree import KeywordTree

port = mor_ffi.load("ahocorapy")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Finding thousands of keywords in a text at once",
    "license": "MIT",
    "url": "https://github.com/abusix/ahocorapy",
    "covers": "`KeywordTree` with `add`, `finalize`, `search` and `search_all`, with and without `case_insensitive`",
    "limits": "Only `str`, no lists of words. Trees can not be pickled. `search_all` finds everything before it returns. "
              "The tree needs memory for its keywords times the number of different characters, and refuses very large ones.",
}


def tree(cls, words, **options):
    t = cls(**options)
    for w in words:
        t.add(w)
    t.finalize()
    return t


def cases():
    rng = random.Random(1)
    for i in range(150):
        letters = rng.choice(["ab", "abcABC", "abcdefghij ", "aé中文😀", "sßSİı"])
        words = ["".join(rng.choice(letters) for _ in range(rng.randrange(1, 7))) for _ in range(rng.randrange(0, 30))]
        text = "".join(rng.choice(letters + "xyz") for _ in range(rng.randrange(0, 200)))
        options = {"case_insensitive": i % 2 == 0}
        yield f"all {i}", lambda: list(tree(KeywordTree, words, **options).search_all(text)), \
            lambda: list(tree(port.KeywordTree, words, **options).search_all(text))
        yield f"one {i}", lambda: tree(KeywordTree, words, **options).search(text), \
            lambda: tree(port.KeywordTree, words, **options).search(text)
    for words, text in [([], "abc"), ([""], "abc"), (["a"], ""), (["a", "a"], "aa"), (["\0"], "a\0b"), (["\ud800"], "x\ud800"),
                        (["he", "she", "his", "hers"], "ushers"), ([["a", "b"]], "ab"), (["a"], ["a"]), ([5], "a")]:
        yield f"{words} in {text!r}", lambda: list(tree(KeywordTree, words).search_all(text)), \
            lambda: list(tree(port.KeywordTree, words).search_all(text))

    def misuse(cls, *steps):
        t = cls()
        for name, *args in steps:
            getattr(t, name)(*args)
        return str(t)
    for steps in [[("search", "a")], [("search_all", "a")], [("finalize",), ("finalize",)], [("finalize",), ("add", "a")], []]:
        yield f"steps {steps}", lambda: misuse(KeywordTree, *steps), lambda: misuse(port.KeywordTree, *steps)


def benches():
    rng = random.Random(2)
    letters = "etaoinshrdlucmfw"

    def word(low=4, high=10):
        return "".join(rng.choice(letters) for _ in range(rng.randrange(low, high)))
    words = [word() for _ in range(2000)]
    text = " ".join(rng.choice(words) if rng.random() < 0.05 else word(2, 9) for _ in range(5000))
    a, b = tree(KeywordTree, words), tree(port.KeywordTree, words)
    c, d = tree(KeywordTree, ["error", "warning"]), tree(port.KeywordTree, ["error", "warning"])
    line = "2026-01-01 12:00:00 host app: all is well"
    yield (f"2,000 keywords in a text of {len(text) // 1000} KB", lambda: list(a.search_all(text)),
           lambda: list(b.search_all(text)))
    yield "2 keywords in a line of 41 characters", lambda: c.search(line), lambda: d.search(line)
    yield ("Build a tree of 2,000 keywords", lambda: str(tree(KeywordTree, words)),
           lambda: str(tree(port.KeywordTree, words)))
