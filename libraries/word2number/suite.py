import random

import mor_ffi
from word2number import w2n

port = mor_ffi.load("word2number")

LIBRARY = {
    "topic": "text",
    "purpose": "English number words to numbers",
    "license": "MIT",
    "url": "https://github.com/akshaynagpal/w2n",
    "covers": "`word_to_num`, with the original's odd results: `one million two thousand` gives 1003002 in both",
    "limits": "ASCII text only. The messages of the errors are shorter.",
}
WORDS = list(w2n.american_number_system)


def cases():
    rng = random.Random(1)
    texts = ["two million twenty three thousand and forty nine", "", " ", "112", "007", "-5", "1.5", "hello", "point",
             "point five", "one point", "one point one point two", "two point twenty five", "a hundred", "hundred",
             "one hundred and one", "ninety-nine", "One Hundred", "thousand five", "million thousand", "five thousand",
             "billion", "thousand million", "one million two thousand", "one billion two million", "five billion one thousand", "one billion two million three thousand", "two billion three", "one two three four five six", "one\tthousand\ntwo",
             "nineteen hundred", "zero", "zero point zero zero one", "three hundred million", "\u0663", "caf\u00e9 one"]
    texts += [" ".join(rng.choice(WORDS + ["and", "apples"]) for _ in range(rng.randrange(1, 9))) for _ in range(600)]
    for text in texts:
        yield text, lambda: w2n.word_to_num(text), lambda: port.word_to_num(text)
    for bad in [5, None, b"one"]:
        yield repr(bad), lambda: w2n.word_to_num(bad), lambda: port.word_to_num(bad)


def benches():
    rng = random.Random(2)
    ones, tens = WORDS[1:20], WORDS[20:28]

    def part():
        return f"{rng.choice(ones[:9])} hundred and {rng.choice(tens)} {rng.choice(ones[:9])}"

    texts = [f"{part()} million {part()} thousand {part()}" for _ in range(500)]
    yield ("Read 500 numbers in the millions", lambda: [w2n.word_to_num(t) for t in texts],
           lambda: [port.word_to_num(t) for t in texts])
    short = ["seven", "forty two", "one hundred"] * 200
    yield "Read 600 short numbers", lambda: [w2n.word_to_num(t) for t in short], lambda: [port.word_to_num(t) for t in short]
    yield ("Read one decimal number", lambda: w2n.word_to_num("two point seven five"),
           lambda: port.word_to_num("two point seven five"))
