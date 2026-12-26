import logging
import random

import mor_ffi
import sacrebleu
from sacrebleu.tokenizers.tokenizer_13a import Tokenizer13a

port = mor_ffi.load("sacrebleu")
logging.getLogger("sacrebleu").setLevel(logging.ERROR)

LIBRARY = {
    "topic": "nlp",
    "purpose": "Scoring translations against references with BLEU",
    "license": "Apache-2.0",
    "url": "https://github.com/mjpost/sacrebleu",
    "covers": "`corpus_bleu`, `sentence_bleu` and `raw_corpus_bleu` with all smoothing methods, for the tokenizers "
              "`13a` (the default) and `none`",
    "limits": "No chrF, TER, confidence intervals, signatures or test sets, and none of the tokenizers for Chinese, "
              "Japanese and Korean. Does not warn about text that looks tokenized. A segment may have up to 65,534 "
              "different words in its references.",
}

WORDS = ("the a cat dog sat on mat house green is was not very old new, and. or; It's \"quoted\" 3.14 1,000 10-20 "
         "well-known (see) e.g. $5 50% don't U.S. &amp; &quot;x&quot; <skipped> naïve Straße 中文 “hm” x/y ... --").split()


def _sentence(rng, n):
    return " ".join(rng.choice(WORDS[:20] if rng.random() < 0.7 else WORDS) for _ in range(n))


def _change(rng, s):
    words = s.split(" ")
    for _ in range(rng.randrange(0, 5)):
        i = rng.randrange(len(words))
        words[i:i + rng.randrange(0, 2)] = [rng.choice(WORDS)]
    return " ".join(words)


def _plain(s):
    return [s.score, s.counts, s.totals, s.precisions, s.bp, s.sys_len, s.ref_len, s.ratio, str(s),
            s.format(4, True), s.format(signature="a:b")]


def cases():
    rng = random.Random(1)
    original = Tokenizer13a()

    def both(label, name, *args, **options):
        return label, lambda: _plain(getattr(sacrebleu, name)(*args, **options)), \
            lambda: _plain(getattr(port, name)(*args, **options))

    marks = list("ab09.,-,.-\n &;<>'\"/\\{}[]()_é中\u3000\xa0\x85\x1c\u2003\u2028\u205f\u1680\u200b\t") + \
        ["&quot;", "&amp;", "&lt;", "&gt;", "<skipped>", "-\n", "amp;", "\ud800"]
    for k in range(400):
        line = "".join(rng.choice(marks) for _ in range(rng.randrange(0, 30)))
        yield f"tokenize {line!r}"[:80], lambda: original(line), lambda: port.tokenize_13a(line)
        other = "".join(rng.choice(marks) for _ in range(rng.randrange(0, 30)))
        yield both(f"marks {k}", "sentence_bleu", line, [other + line, other], tokenize=rng.choice(["13a", "none"]))
    for k in range(400):
        refs = [_sentence(rng, rng.randrange(1, 30))]
        refs += [_change(rng, refs[0]) for _ in range(rng.randrange(0, 4))]
        options = {"smooth_method": rng.choice(["exp", "floor", "add-k", "none"]), "lowercase": rng.random() < 0.3,
                   "smooth_value": rng.choice([None, None, 0.5, 2]), "tokenize": rng.choice(["13a", "13a", "none", None]),
                   "use_effective_order": rng.random() < 0.6}
        yield both(f"sentence {k}", "sentence_bleu", _change(rng, refs[0]), refs, **options)
    for k in range(60):
        n = rng.randrange(1, 40)
        refs = [[_sentence(rng, rng.randrange(1, 25)) for _ in range(n)]]
        refs += [[_change(rng, r) for r in refs[0]] for _ in range(k % 3)]
        hyps = [_change(rng, r) for r in refs[0]]
        yield both(f"corpus {k}", "corpus_bleu", hyps, refs, lowercase=k % 2 == 0,
                   smooth_method=["exp", "floor", "add-k", "none"][k % 4])
        yield both(f"raw {k}", "raw_corpus_bleu", hyps, refs)
        if len(refs) > 1:
            yield both(f"missing {k}", "corpus_bleu", hyps, [refs[0], [None if rng.random() < 0.5 else r for r in refs[1]]])
        yield both(f"short refs {k}", "corpus_bleu", hyps, [refs[0][:n // 2 + 1]])
    good = ["a b c d e"]
    for label, name, args, options in [
        ("same", "corpus_bleu", (good, [good]), {}), ("empty hyp", "corpus_bleu", ([""], [good]), {}),
        ("empty ref", "corpus_bleu", (good, [[""]]), {}), ("both empty", "sentence_bleu", ("", [""]), {}),
        ("one word", "sentence_bleu", ("a", ["a"]), {}), ("one word all", "sentence_bleu", ("a", ["a"]),
                                                           {"use_effective_order": False}),
        ("no hyps", "corpus_bleu", ([], [good]), {}), ("no refs", "corpus_bleu", (good, []), {}),
        ("empty refs", "corpus_bleu", (good, [[]]), {}), ("refs none", "corpus_bleu", (good, None), {}),
        ("none hyp", "corpus_bleu", (["a", None], [["a", "b"]]), {}), ("no ref", "sentence_bleu", ("a b", [None]), {}),
        ("second refs empty", "corpus_bleu", (good, [good, []]), {}), ("text refs", "sentence_bleu", ("a", "a"), {}),
        ("text hyps", "corpus_bleu", ("abc", [["a", "b", "d"]]), {}), ("list hyp", "sentence_bleu", (["a"], ["a"]), {}),
        ("number", "corpus_bleu", ([1], [good]), {}), ("bytes", "sentence_bleu", (b"a", ["a"]), {}),
        ("method", "corpus_bleu", (good, [good]), {"smooth_method": "x"}),
        ("tokenizer", "corpus_bleu", (good, [good]), {"tokenize": "x"}),
        ("chinese", "corpus_bleu", (good, [good]), {"tokenize": "zh"}),
        ("add-k 0", "corpus_bleu", (["a b c"], [good]), {"smooth_method": "add-k", "smooth_value": 0}),
        ("repeats", "sentence_bleu", ("a " * 300, ["a " * 200, "a " * 400]), {}),
    ]:
        yield both(label, name, *args, **options)


def benches():
    rng = random.Random(2)
    refs = [_sentence(rng, 25) for _ in range(300)]
    second = [_change(rng, r) for r in refs]
    hyps = [_change(rng, r) for r in refs]
    yield "300 sentences, one reference each", lambda: _plain(sacrebleu.corpus_bleu(hyps, [refs])), \
        lambda: _plain(port.corpus_bleu(hyps, [refs]))
    yield "300 sentences, two references, small letters", \
        lambda: _plain(sacrebleu.corpus_bleu(hyps, [refs, second], lowercase=True)), \
        lambda: _plain(port.corpus_bleu(hyps, [refs, second], lowercase=True))
    yield "One sentence", lambda: _plain(sacrebleu.sentence_bleu(hyps[0], [refs[0]])), \
        lambda: _plain(port.sentence_bleu(hyps[0], [refs[0]]))
