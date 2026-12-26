import random

import diff_match_patch as original
import mor_ffi

port = mor_ffi.load("diff-match-patch")

LIBRARY = {
    "topic": "formats",
    "purpose": "Finding the differences between two texts, character by character",
    "license": "Apache-2.0",
    "url": "https://github.com/diff-match-patch-python/diff-match-patch",
    "covers": "`diff_main`, `diff_cleanupSemantic`, `diff_cleanupEfficiency` and `diff_levenshtein`, with `Diff_Timeout` and `Diff_EditCost`",
    "limits": "No matching and no patches. Both stop looking for a better diff after `Diff_Timeout`, one second unless you change it, "
              "so for large texts the slower original can return a coarser diff. The tests set no time limit or one that neither reaches. "
              "Texts of more than 600,000 lines are refused. "
              "For two equal or very short texts the original is faster, because a call to Blood costs more than the work. "
              "Overlaps between edits are found with another method, which stays fast for repeated text.",
}
WORDS = "the cat sat on a mat, and then it ran home. Why? Nobody knows it\nfor\r\nsure (yet) é 日本 x1 _ \n\n".split(" ")


def run(module, a, b, timeout=0, lines=True, cost=4):
    d = module.diff_match_patch()
    d.Diff_Timeout, d.Diff_EditCost = timeout, cost
    raw = d.diff_main(a, b, lines)
    results = [list(raw), d.diff_levenshtein(raw)]
    for clean in (d.diff_cleanupSemantic, d.diff_cleanupEfficiency):
        diffs = list(raw)
        clean(diffs)
        results.append(diffs)
    return results


def clean(module, diffs, kind, cost=4):
    d = module.diff_match_patch()
    d.Diff_EditCost = cost
    diffs = list(diffs)
    getattr(d, kind)(diffs)
    return diffs


def change(rng, words, rate):
    out = []
    for w in words:
        r = rng.random()
        out += [w] if r > rate else [] if r < rate / 3 else [w, rng.choice(WORDS)] if r < rate / 2 else [rng.choice(WORDS)]
    return out


def cases():
    rng = random.Random(23)
    pairs = [("", ""), ("", "a"), ("a", ""), ("a", "a"), ("a", "b"), ("abc", "ab123c"), ("a123bc", "abc"), ("a123b456c", "abc"), ("Apples are a fruit.",
             "Bananas are also fruit."), ("ax\t", "\u0680x\0"), ("1ayb2", "abxab"), ("abcy", "xaxcxabc"), ("a [[Pennsylvania]] and [[New", " and [[Pennsylvania]]"),
             ("cat", "map"), ("qHilloHelloHew", "xHelloHeHulloy"), ("1234567890", "a345678z"), ("a\nb\n" * 80, "a\nc\n" * 80), ("x" * 200, "x" * 150 + "y"),
             ("\ud800a", "a\udc00"), ("😀😁", "😀😂"), ("a" * 300, "b" * 300), ("a\r\n\r\nb", "a\r\nb"), (None, "a")]
    for _ in range(700):
        letters = rng.choice(["ab", "abc", "ab \n", "abcdefgh", "aé1 .\r\n"])
        pairs.append(tuple("".join(rng.choice(letters) for _ in range(rng.randrange(rng.choice([4, 12, 40])))) for _ in range(2)))
    for _ in range(300):
        words = [rng.choice(WORDS) for _ in range(rng.randrange(5, 120))]
        pairs.append((" ".join(words), " ".join(change(rng, words, rng.choice([0.05, 0.2, 0.5])))))
    for _ in range(80):
        lines = [" ".join(rng.choice(WORDS) for _ in range(rng.randrange(6))) for _ in range(rng.randrange(5, 60))]
        pairs.append(("\n".join(lines), "\n".join(line if rng.random() < 0.8 else rng.choice(lines + ["new"]) for line in lines)))
    for a, b in pairs:
        for timeout in (0, 100):
            for lines in (True, False) if a and len(a) > 100 else (True,):
                yield f"{a!r:.80} {b!r:.80} {timeout} {lines}", lambda: run(original, a, b, timeout, lines), lambda: run(port, a, b, timeout, lines)
    for k in range(2500):
        letters = rng.choice(["ab", "ab \n", "a.é \r\n1"])
        least = 0 if k % 3 == 0 else 1
        diffs = [(rng.choice([-1, 0, 1]), "".join(rng.choice(letters) for _ in range(rng.randrange(least, 6)))) for _ in range(rng.randrange(8))]
        cost = rng.choice([4, 4, 3, 6, 2.5, 0, -1])
        yield f"semantic {diffs!r}", lambda: clean(original, diffs, "diff_cleanupSemantic"), lambda: clean(port, diffs, "diff_cleanupSemantic")
        yield f"cost {cost} {diffs!r}", lambda: clean(original, diffs, "diff_cleanupEfficiency", cost), lambda: clean(port, diffs, "diff_cleanupEfficiency", cost)
    yield "a deadline", lambda: original.diff_match_patch().diff_main("a", "b", True, 1e12), lambda: port.diff_match_patch().diff_main("a", "b", True, 1e12)


def benches():
    rng = random.Random(24)
    words = [rng.choice(WORDS) for _ in range(1500)]
    a, b = " ".join(words), " ".join(change(rng, words, 0.05))
    c, d = original.diff_match_patch(), port.diff_match_patch()
    c.Diff_Timeout = d.Diff_Timeout = 60.0
    raw = c.diff_main(a, b)
    yield f"Compare two texts of {len(a):,} characters", lambda: c.diff_main(a, b), lambda: d.diff_main(a, b)
    yield (f"Semantic cleanup of {len(raw)} parts", lambda: clean(original, raw, "diff_cleanupSemantic"),
           lambda: clean(port, raw, "diff_cleanupSemantic"))
    yield "Compare two short sentences", lambda: c.diff_main("The quick brown fox.", "The slow brown dog."), lambda: d.diff_main("The quick brown fox.", "The slow brown dog.")
    yield "Compare two equal words", lambda: c.diff_main("word", "word"), lambda: d.diff_main("word", "word")
