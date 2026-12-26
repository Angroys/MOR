import random

import mor_ffi
from vaderSentiment.vaderSentiment import BOOSTER_DICT, NEGATE, SPECIAL_CASES, SentimentIntensityAnalyzer

port = mor_ffi.load("vaderSentiment")
O, P = SentimentIntensityAnalyzer(), port.SentimentIntensityAnalyzer()

LIBRARY = {
    "topic": "nlp",
    "purpose": "Whether a short English text is positive or negative",
    "license": "MIT",
    "url": "https://github.com/cjhutto/vaderSentiment",
    "covers": "`SentimentIntensityAnalyzer().polarity_scores` with all rules, the whole lexicon and all emoji",
    "limits": "The lexicon is part of the library, so it cannot be changed or replaced. The original makes small "
              "letters of the whole text again for each word with a value, so long texts gain more than short ones.",
}

SENTENCES = [
    "VADER is smart, handsome, and funny.", "VADER is VERY SMART, uber handsome, and FRIGGIN FUNNY!!!",
    "The book was good.", "At least it isn't a horrible book.", "The plot was good, but the characters are uncompelling "
    "and the dialog is not great.", "Today SUX!", "Today only kinda sux! But I'll get by, lol", "Make sure you :) or :D "
    "today!", "Catch utf-8 emoji such as 💘 and 💋 and 😁", "Not bad at all", "Without a doubt, an excellent idea.",
    "I never thought this so good???", "It was the least impressive show", "He is kind of a bad ass", "yeah right, "
    "it was a bus stop to die for", "No good or great plans", "No problems, no worries!", "The service here is the shit",
]


def cases():
    rng = random.Random(1)

    def both(text):
        return repr(text)[:80], lambda: O.polarity_scores(text), lambda: P.polarity_scores(text)

    for s in SENTENCES + [s.upper() for s in SENTENCES] + [s.replace(" ", "  ") for s in SENTENCES]:
        yield both(s)
    lexicon = list(O.lexicon)
    for i in range(0, len(lexicon), 60):  # every word of the lexicon, also those that never match
        yield both(" ".join(lexicon[i:i + 60]))
        yield both(" so ".join(w.upper() for w in lexicon[i:i + 60]))
    emoji = list(O.emojis)
    for i in range(0, len(emoji), 100):
        yield both("".join(emoji[i:i + 100]))
        yield both(" ".join(emoji[i:i + 100]))
    rules = list(BOOSTER_DICT) + NEGATE + 4 * list(SPECIAL_CASES) + 8 * ["no", "nor", "or", "least", "at", "very",
            "never", "so", "this", "without", "doubt", "kind", "of", "but", "But", "the", "just", "enough"]
    ends = ["", "", "", "", "!", "?", "!!", "???", ",", ".", "...", ")", "'"]
    for k in range(1500):
        words = []
        for _ in range(rng.randrange(1, 14)):
            w = rng.choice(rng.choice([rules, rules, lexicon, lexicon, ["table", "is", "a", "x"], emoji]))
            w = w.upper() if rng.random() < 0.15 else w.title() if rng.random() < 0.1 else w
            words.append(rng.choice(["", "", "", "(", "\""]) + w + rng.choice(ends))
        yield both(rng.choice([" ", " ", " ", "\n", "\u3000"]).join(words))
    parts = list("aZé É ßǅªº×÷ıİKÅΣςж Ж中\u200d\ufe0f\xa0\x85\x1c\0\t!?.'’“”©ℹⓂ😀❤ⅷⅧ") + ["n't", "good", "BAD", "\ud800"]
    for k in range(600):
        yield both("".join(rng.choice(parts) for _ in range(rng.randrange(1, 25))))
    for text in ("", " ", "\n", "!", "?!?!?!", "but", "but but good but bad", "good " * 200, "bad!" * 9, "a" * 5000,
                 "n't good", "DON'T like", "least good", "at least good", "very least good", None, 5, b"good"):
        yield both(text)
    yield "own lexicon", lambda: SentimentIntensityAnalyzer("vader_lexicon.txt").polarity_scores("good"), \
        lambda: port.SentimentIntensityAnalyzer("my.txt").polarity_scores("good")


def benches():
    rng = random.Random(2)
    posts = [" ".join(rng.sample(SENTENCES, 2)) for _ in range(100)]
    long = " ".join(rng.choice(SENTENCES) for _ in range(100))
    yield "100 short posts, one by one", lambda: [O.polarity_scores(p) for p in posts], \
        lambda: [P.polarity_scores(p) for p in posts]
    yield "One text of 100 sentences", lambda: O.polarity_scores(long), lambda: P.polarity_scores(long)
    yield "One sentence of 4 words", lambda: O.polarity_scores("The book was good."), \
        lambda: P.polarity_scores("The book was good.")
