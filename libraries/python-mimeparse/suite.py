import random

import mimeparse
import mor_ffi

port = mor_ffi.load("python-mimeparse")

LIBRARY = {
    "topic": "formats",
    "purpose": "HTTP Accept headers and the best media type for them",
    "license": "MIT",
    "url": "https://github.com/falconry/python-mimeparse",
    "covers": "`best_match`, `quality`, `quality_parsed`, `quality_and_fitness_parsed`, `parse_media_range` and "
              "`parse_mime_type`",
    "limits": "Parameter names must be ASCII, and so must the text of a `q` value. Lone surrogates are not covered. Ranges "
              "that are already parsed must be plain tuples of texts and a dictionary of texts, as `parse_media_range` "
              "returns them.",
}

BROWSER = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
KINDS = ["text", "application", "image", "*", " text ", "TEXT", "é", "\u2003x"]
SUBS = ["html", "plain", "json", "xml", "*", "xbel+xml", "vnd.api+json", "", " html", "日本"]
NAMES = ["q", "q", "q", "q", "Q", "level", "charset", "v", " level ", "Level", ""]
VALUES = ["0.5", "1", "0", "0.7", ".3", "1.5", "-1", "", "x", "nan", "inf", "1e-1", "1_0e-1", "0_1", "1__0", " 0.25 ", '"0.5"', '"a;b"', '"a,b"', '"\\"x\\""',
          '"\\\\"', '"', '""', "utf-8", "2", "+.5", "0.", ".", "1e", "\u20030.5", "é", '"a\\\\"b"', "=", "0.1234567890123456789", "1e-400", "-0"]


def _media(rng):
    text = rng.choice(KINDS) + "/" + rng.choice(SUBS)
    if rng.random() < 0.05:
        text = rng.choice(["*", "", "text", "a/b/c", "/", " ", "text/", '"', "*/", " * "])
    for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
        text += rng.choice([";", ";", "; ", " ; ", ";;"]) + rng.choice(NAMES)
        if rng.random() < 0.95:
            text += "=" + rng.choice(VALUES)
    return text


def cases():
    rng = random.Random(1)
    fixed = ["application/xml;q=1", "application/xml", "application/xml;q=", "application/xml ; q=1;b=other", "application/xml ; q=2;b=other", " *; q=.2",
             "*", "", ";", "a/b;", "a/b;;", ";a/b", 'a/b;x="1;2";y=3', 'a/b;x="1;2', 'a/b;x=\\"1;2', "a/b;K\u212a=1", "a/b;q=\u0661", "a/b;q=1;q=0.5",
             "a/b;Q=0.5", "a/b;\x85x\xa0=\u30002", "a/b;" + "x" * 20000 + "=1", "a/b;q=\ud800", None, 5]
    for text in fixed + [_media(rng) for _ in range(300)]:
        yield f"range {text!r:.60}", lambda: mimeparse.parse_media_range(text), lambda: port.parse_media_range(text)
        yield f"type {text!r:.60}", lambda: mimeparse.parse_mime_type(text), lambda: port.parse_mime_type(text)
        header = ",".join(_media(rng) for _ in range(rng.randrange(1, 5)))
        yield f"quality {text!r:.30} {header!r:.60}", lambda: mimeparse.quality(text, header), lambda: port.quality(text, header)
    simple = ["text/html", "text/plain", "application/json", "text/html;level=1", "text/html;level=2;q=0.4", "image/png", "*/*", "text/*;q=0.3", "*/*;q=0.5",
              "application/xml;q=0", "*;q=0.1", "text/html;q=0.7", "application/json;charset=utf-8;q=0.9", "image/*;q=0.0", " ", "text/html;level=1;q=0.2"]
    for i in range(400):
        supported = [rng.choice(simple[:7]) for _ in range(rng.randrange(1, 6))]
        header = rng.choice([",", ", "]).join(rng.choice(simple) for _ in range(rng.randrange(1, 7)))
        yield f"best {supported} {header!r}", lambda: mimeparse.best_match(supported, header), lambda: port.best_match(supported, header)
        try:
            ranges = [mimeparse.parse_media_range(r) for r in header.split(",")]
        except ValueError:
            continue
        yield (f"parsed {supported[0]} {header!r}", lambda: mimeparse.quality_and_fitness_parsed(supported[0], ranges),
               lambda: port.quality_and_fitness_parsed(supported[0], ranges))
        yield (f"quality {supported[0]} {header!r}", lambda: mimeparse.quality(supported[0], header), lambda: port.quality(supported[0], header))
    for supported, header in [([], "a/b"), (["a/b"], ""), (["a/b"], " , "), (["é/b", "a/b"], "*/*"), (["a"], "*"), (("a/b", "text/plain"), BROWSER), ([5], "*")]:
        yield f"best {supported} {header!r}", lambda: mimeparse.best_match(supported, header), lambda: port.best_match(supported, header)
    for q in ["5", "nan", "x", None]:
        ranges = [("a", "b", {"q": q}), ("a", "*", {"q": "0.5"})]
        yield f"parsed q {q}", lambda: mimeparse.quality_parsed("a/b", ranges), lambda: port.quality_parsed("a/b", ranges)
    yield "parsed without q", lambda: mimeparse.quality_parsed("a/b", [("a", "b", {})]), lambda: port.quality_parsed("a/b", [("a", "b", {})])


def benches():
    supported = ["application/xml", "application/json", "text/html"]
    headers = [BROWSER, "application/json, text/plain, */*", "text/*;q=0.5,*/*; q=0.1", "application/json"]
    mimes = ["text/html", "text/plain", "image/jpeg", "text/html;level=2", "text/html;level=3"]
    accept = "text/*;q=0.3, text/html;q=0.7, text/html;level=1, text/html;level=2;q=0.4, */*;q=0.5"
    yield ("Best of 3 types for a browser's Accept header", lambda: mimeparse.best_match(supported, BROWSER), lambda: port.best_match(supported, BROWSER))
    yield ("Best of 3 types for 4 headers", lambda: [mimeparse.best_match(supported, h) for h in headers],
           lambda: [port.best_match(supported, h) for h in headers])
    yield ("Quality of 5 types", lambda: [mimeparse.quality(m, accept) for m in mimes], lambda: [port.quality(m, accept) for m in mimes])
    yield ("Parse one media range", lambda: mimeparse.parse_media_range("application/json;charset=utf-8;q=0.9"),
           lambda: port.parse_media_range("application/json;charset=utf-8;q=0.9"))
