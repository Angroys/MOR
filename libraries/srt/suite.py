import io
import random
from datetime import timedelta

import srt
import mor_ffi

port = mor_ffi.load("srt")

LIBRARY = {
    "topic": "formats",
    "purpose": "SRT subtitles: read, sort and write",
    "license": "MIT",
    "url": "https://github.com/cdown/srt",
    "covers": "`parse` with `ignore_errors`, `compose` with all options, `sort_and_reindex`, `make_legal_content`, "
              "`Subtitle.to_srt`, `srt_timestamp_to_timedelta` and `timedelta_to_srt_timestamp`",
    "limits": "`parse` reads the whole text before it returns the first subtitle, and writes no log messages. A number with "
              "more than 12 digits, a NUL in a subtitle that is written, and subtitles with and without an index at the same "
              "time are refused. None of the command line tools.",
}
WORDS = ["Hello there.", "- What?", "<i>Nu \u015ftiu</i>", "\u4f60\u597d", "12", "7\n8", "", "a -- b", "00:00:01", "\U0001f600 ok", "3.5", "x\u00a0y", "-1"]


def stamp(rng):
    d = rng.choice(["::,"] * 12 + ["::.", "...", "\uff1a\uff1a\uff0c", "\u3002:\uff0e", ":,:"])
    text = f"{rng.randrange(3):02}{d[0]}{rng.randrange(60):02}{d[1]}{rng.randrange(60):02}{d[2]}{rng.randrange(1000):03}"
    return text if rng.random() < .93 else rng.choice([text[:-4], text[:-3], text + "0", text[1:], "0" * 20 + text, "9999" + text])


def block(rng, i, eol):
    index = rng.choice([str(i)] * 12 + ["", f"{i}.5", f"-{i}", f"{i}.", f"{i} ", f"{i}{eol}", "00" + str(i), "-0.7", "x"])
    arrow = rng.choice([" --> "] * 12 + ["-->", " -> ", " - > ", "--  >", "  -->  ", " --> \t"])
    note = rng.choice([""] * 8 + [" X1:10 X2:20", " ", "  two", "\u00e9", " a\rb"])
    body = eol.join(rng.choice(WORDS) for _ in range(rng.choice([0, 1, 1, 1, 2, 2, 3])))
    gap = rng.choice([eol * 2] * 12 + [eol, eol * 3, eol * 4, eol + " " + eol, "", eol + "\u2003" + eol])
    return (index + eol if index else "") + stamp(rng) + arrow + stamp(rng) + note + eol + body + gap


def made(rng):
    eol = rng.choice(["\n", "\n", "\n", "\r\n", "\r\n"])
    text = "".join(block(rng, i + 1, eol) for i in range(rng.randrange(1, 9)))
    if rng.random() < .2:
        at = rng.randrange(len(text) + 1)
        text = text[:at] + rng.choice(["", "\n", "\r", "5", ":", " ", "-", "\n\n", "\0", "z"]) + text[at + rng.randrange(4):]
    return rng.choice([""] * 8 + ["\ufeff", " \n", "\u2028", "\ufeff\n", "junk\n"]) + text


def clean(rng, count):
    out, at = [], 0
    for i in range(count):
        at += rng.randrange(1, 4000)
        end = at + rng.randrange(500, 5000)
        out.append(f"{i + 1}\n{srt.timedelta_to_srt_timestamp(timedelta(milliseconds=at))} --> "
                   f"{srt.timedelta_to_srt_timestamp(timedelta(milliseconds=end))}\n"
                   + "\n".join(" ".join(rng.choice(["the", "tunnel", "spoons", "city", "we", "release", "it", "caf\u00e9"]) for _ in range(rng.randrange(3, 9)))
                               for _ in range(rng.choice([1, 2]))) + "\n\n")
        at = end
    return "".join(out)


def read(module, text, **options):
    """The subtitles, and the error that ended the reading."""
    out = []
    try:
        for s in module.parse(text, **options):
            out.append((s.index, s.start, s.end, s.content, s.proprietary))
    except module.SRTParseError as e:
        return out, str(e), e.expected_start, e.actual_start, e.unmatched_content
    return out


def values(subs):
    return [(s.index, s.start, s.end, s.content, s.proprietary) for s in subs]


def subtitles(module, rows):
    return [module.Subtitle(i, a, b, c, p) for i, a, b, c, p in rows]


def cases():
    rng = random.Random(1)
    fixed = ["", " ", "\n", "\ufeff", "x", "1", "0:0:0-->0:0:0", "0:0:0-->0:0:0\r", "0:0:0-->0:0:0\n", "1\n0:0:0-->0:0:0\n\n\n\n",
             "1\n00:00:01,000 --> 00:00:02,000\na\n\n\n2\n00:00:03,000 --> 00:00:04,000\nb", "1\n0:0:1 --> 0:0:2\na\n2\n0:0:3 --> 0:0:4\nb\n",
             "1\n0:0:1 --> 0:0:2\n\n0:0:3 --> 0:0:4\nb\n", "1\n0:0:1 --> 0:0:2\n0:0:3 --> 0:0:4\nb\n", "\ufeff 1\n0:0:1 --> 0:0:2\nx",
             "1\n0:0:1 --> 0:0:2\nx\n\nnot a time\n\n3\n0:0:1 --> 0:0:2\ny", "--5\n0:0:1 --> 0:0:2\nx", "1\n0:0:1 --> 0:0:2\nx\n\n\ud800",
             "1\n9999999999999:0:1 --> 0:0:2\nx", "1\n999999999999:0:1 --> 0:0:2\nx", "\u0661\n0:0:1 --> 0:0:2\nx", clean(rng, 60)]
    for text in fixed + [made(rng) for _ in range(700)]:
        yield f"parse {text[:90]!r}", lambda: read(srt, text), lambda: read(port, text)
        yield f"lenient {text[:90]!r}", lambda: read(srt, text, ignore_errors=True), lambda: read(port, text, ignore_errors=True)
    yield "parse a file", lambda: read(srt, io.StringIO(fixed[10])), lambda: read(port, io.StringIO(fixed[10]))
    yield "parse a number", lambda: read(srt, 5), lambda: read(port, 5)
    for _ in range(300):
        rows = []
        for i in range(rng.randrange(0, 7)):
            start = timedelta(milliseconds=rng.choice([rng.randrange(-500, 9000), rng.randrange(0, 4), rng.randrange(400000000)]), microseconds=rng.randrange(1000))
            rows.append((rng.choice([i, i, rng.randrange(3), rng.randrange(-5, 10 ** 6)] + [None] * (rng.random() < .1)), start,
                         start + timedelta(milliseconds=rng.randrange(-50, 5000)),
                         rng.choice(["", "\n", "\n\n", " ", "\u2003\n"]) * rng.randrange(2) + rng.choice(WORDS) + rng.choice(["", "\n", "\n\n", "\n\n\n"]) + rng.choice(WORDS),
                         rng.choice(["", "", None, "X1:1", "\u00e9"])))
        options = {"reindex": rng.random() < .7, "start_index": rng.choice([1, 1, 0, 50, -3]), "strict": rng.random() < .7,
                   "eol": rng.choice([None, "\n", "\r\n", "|"]), "in_place": rng.random() < .3}
        yield (f"compose {rows} {options}", lambda: srt.compose(subtitles(srt, rows), **options),
               lambda: port.compose(subtitles(port, rows), **options))
        skip = rng.random() < .6
        yield (f"sort {rows} {skip}", lambda: values(srt.sort_and_reindex(subtitles(srt, rows), skip=skip)),
               lambda: values(port.sort_and_reindex(subtitles(port, rows), skip=skip)))
        if rows:
            yield f"one {rows[0]}", lambda: subtitles(srt, rows)[0].to_srt(), lambda: subtitles(port, rows)[0].to_srt()
            yield f"legal {rows[0][3]!r}", lambda: srt.make_legal_content(rows[0][3]), lambda: port.make_legal_content(rows[0][3])
            yield f"time {rows[0][1]}", lambda: srt.timedelta_to_srt_timestamp(rows[0][1]), lambda: port.timedelta_to_srt_timestamp(rows[0][1])
        text = stamp(rng) + rng.choice([""] * 9 + ["\n", "\n\n", " ", "x"])
        yield f"time {text!r}", lambda: srt.srt_timestamp_to_timedelta(text), lambda: port.srt_timestamp_to_timedelta(text)
    for text in ("", "1:2", "1:2:3", "1:2:3:", "1:2:3:4:5", "-1:2:3", "0:0:0", "\u0661:2:3"):
        yield f"time {text!r}", lambda: srt.srt_timestamp_to_timedelta(text), lambda: port.srt_timestamp_to_timedelta(text)


def benches():
    text = clean(random.Random(2), 1000)
    one, other = list(srt.parse(text)), list(port.parse(text))
    yield "Read 1,000 subtitles", lambda: values(srt.parse(text)), lambda: values(port.parse(text))
    yield "Write 1,000 subtitles", lambda: srt.compose(one), lambda: port.compose(other)
    yield ("Read one time", lambda: srt.srt_timestamp_to_timedelta("01:23:04,567"), lambda: port.srt_timestamp_to_timedelta("01:23:04,567"))
