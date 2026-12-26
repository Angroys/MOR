import random

import mor_ffi
from titlecase import titlecase

port = mor_ffi.load("titlecase")

LIBRARY = {
    "topic": "text",
    "purpose": "Headlines in title case",
    "license": "MIT",
    "url": "https://github.com/ppannuto/python-titlecase",
    "covers": "`titlecase` with `small_first_last` and `preserve_blank_lines`",
    "limits": "ASCII text only. No callback and no own list of small words. Compared with the `regex` package installed, "
              "which the original uses if it is there.",
}
TITLES = """Q&A with steve jobs: 'that's what happens in technology'
What is AT&T's problem?
Apple deal with AT&T falls through
this v that
this v. that
this vs. that
the SEC's Apple probe: what you need to know
'by the way, small word at the start but within quotes.'
Small word at end is nothing to be afraid of
starting sub-phrase with a small word: a trick, perhaps?
Sub-phrase with a small word in quotes: 'a trick, perhaps?'
"Nothing to Be Afraid of?"
a thing
Dr. Strangelove (or: how I Learned to Stop Worrying and Love the Bomb)
  this is trimming
IF IT'S ALL CAPS, FIX IT
What could/should be done about slashes?
Never touch paths like /var/run before/after /boot
Bill mcDougal and mr. macDonald of MCDONALDS and mcr
your hair[cut] looks (nice)
keep that colo(u)r
leave Q&A unscathed
piña colada while you listen to ænima
start title - end title
KEEP UNDERSCORES _the_ dl.google.com/x U.S.A. O'NEILL d'artagnan L'oreal's o'clock's
the first of the v. short words: v. a man. another: via vs. them. vs""".split("\n")


def cases():
    rng = random.Random(1)
    words = " ".join(TITLES).split() + ["a", "an", "THE", "of", "v.", "vs.", "St", "ltd", "BTW", "mrs", "-", "--", "//", "''",
                                        "x.y", "a.", "(a)", "to:", "U.S", "A.B.C", "M.", "o's's", "2nd", "a_b", "_a", "<a>"]
    texts = TITLES + [t.upper() for t in TITLES] + [t.lower() for t in TITLES] + ["", " ", "\n", "a\n\n\nb\r\nthe", "\ta b"]
    texts += [rng.choice(["{}", "{}", "{}", "{}\n\n{}"]).format(*[rng.choice(" \t ").join(
        rng.choice(words) for _ in range(rng.randrange(1, 9))) for _ in range(2)]) for _ in range(900)]
    texts += [t.upper() for t in texts[-300:]]
    texts += ["".join(rng.choice("abovsAMcdr.'-/: !(_") for _ in range(rng.randrange(1, 12))) for _ in range(1500)]
    for t in texts:
        yield repr(t), lambda: titlecase(t), lambda: port.titlecase(t)
        yield f"no first or last {t!r}", lambda: titlecase(t, small_first_last=False), lambda: port.titlecase(
            t, small_first_last=False)
        yield f"blank lines {t!r}", lambda: titlecase(t, preserve_blank_lines=True), lambda: port.titlecase(
            t, preserve_blank_lines=True)


def benches():
    titles = [t for t in TITLES if t.isascii()] * 4
    text = "\n".join(titles)
    yield (f"{len(titles)} headlines, one call each", lambda: [titlecase(t) for t in titles],
           lambda: [port.titlecase(t) for t in titles])
    yield "The same as one text", lambda: titlecase(text), lambda: port.titlecase(text)
    yield "One word", lambda: titlecase("hello"), lambda: port.titlecase("hello")
