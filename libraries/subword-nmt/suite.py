import io
import random

from subword_nmt.apply_bpe import BPE
from subword_nmt.learn_bpe import learn_bpe
import mor_ffi

port = mor_ffi.load("subword-nmt")

LIBRARY = {
    "topic": "nlp",
    "purpose": "Word pieces for translation models (BPE)",
    "license": "MIT",
    "url": "https://github.com/rsennrich/subword-nmt",
    "covers": "`apply_bpe.BPE` with `segment`, `segment_tokens` and `process_line`, for both versions of the codes file",
    "limits": "No learning of new codes, no vocabulary, no glossaries and no dropout. A wrong line in the codes raises "
              "`ValueError`, where the original ends the program. The original remembers the words it has seen, which makes "
              "repeated words fast. The port splits each word again.",
}


def words(rng, n, letters="etaoinshrdlu"):
    parts = ["".join(rng.choices(letters, k=rng.randrange(1, 4))) for _ in range(40)]
    return ["".join(rng.choices(parts, k=rng.randrange(1, 5))) for _ in range(n)]


def learn(text, merges):
    out = io.StringIO()
    learn_bpe(io.StringIO(text), out, merges, min_frequency=1)
    return out.getvalue()


def cases():
    rng = random.Random(1)
    for k in range(12):
        letters = rng.choice(["etaoinshrdlu", "ab", "aäbπ漢🙂", "</w>x", "abc@"])
        text = " ".join(words(rng, 200, letters))
        codes = learn(text, rng.choice([5, 60, 300]))
        if k % 3 == 0:  # the older format has the end mark as a symbol of its own
            codes = codes.replace("#version: 0.2\n", "")
            codes += "".join(f"{c} </w>\n" for c in letters)
        options = {"merges": rng.choice([-1, -1, 10]), "separator": rng.choice(["@@", "@@", "￭", ""])}
        a, b = BPE(io.StringIO(codes), **options), port.BPE(io.StringIO(codes), **options)
        for _ in range(25):
            line = rng.choice(["", " ", "\n", "  "]) + rng.choice([" ", "  "]).join(
                rng.choice([text.split(" "), words(rng, 20, letters), ["q", "é", "a\tb", "x\u2028y", "</w>", "w>"]])[:rng.randrange(20)]
            ) + rng.choice(["", "\n", " \r\n"])
            yield f"line {k} {line!r}", lambda: a.process_line(line), lambda: b.process_line(line)
            tokens = line.split(" ") + ["two words"] * (rng.random() < 0.2)
            yield f"tokens {k} {tokens}", lambda: a.segment_tokens(tokens), lambda: b.segment_tokens(tokens)
    yield "no tokens", lambda: a.segment_tokens([]), lambda: b.segment_tokens([])
    yield "dropout", lambda: a.segment("ab", 0.5), lambda: b.segment("ab", 0.5)


def benches():
    rng = random.Random(2)
    corpus = words(rng, 3000)
    codes = learn(" ".join(corpus), 1000)
    text = " ".join(words(random.Random(3), 500) + corpus[:500])
    a, b = BPE(io.StringIO(codes)), port.BPE(io.StringIO(codes))

    def new_words():
        a.cache.clear()
        return a.segment(text)
    yield "Split 1,000 words, first time", new_words, lambda: b.segment(text)
    yield "Split the same 1,000 words again", lambda: a.segment(text), lambda: b.segment(text)
    yield "Split one known word", lambda: a.segment(corpus[0]), lambda: b.segment(corpus[0])
    yield ("Load 1,000 merges", lambda: BPE(io.StringIO(codes)).segment("hello"),
           lambda: port.BPE(io.StringIO(codes)).segment("hello"))
