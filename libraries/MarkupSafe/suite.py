import random

import markupsafe
import mor_ffi

port = mor_ffi.load("MarkupSafe")

LIBRARY = {
    "topic": "formats",
    "purpose": "Escaping text for HTML",
    "license": "BSD-3-Clause",
    "url": "https://github.com/pallets/markupsafe",
    "compiled": True,
    "covers": "`escape`, `escape_silent` and `Markup.striptags`",
    "limits": "The original is already written in C, so this port is not faster on short texts. `Markup` only marks the "
              "text: it has no escaping string methods or operators. `striptags` refuses text with entities such as "
              "`&amp;`, and lone surrogates are refused.",
}


class Html:
    def __html__(self):
        return "<b>&</b>"


def cases():
    rng = random.Random(1)
    alphabet = ["a", "b c", "<", ">", "&", "'", '"', "é", "日本", "\n", "\t", "<!--", "-->", "\u00a0", "\u2003", "\0", "😀",
                "<b>", "</b>", "\x1f", "\x85", "\u3000", " "]
    values = ["", "plain", "<script>alert('x')</script>", None, 5, 1.5, Html(), ["<"], markupsafe.Markup("<b>"),
              "\ud800", "a\u200bb", "<!-- a", "a <b", "<!-->x-->y", "<!--->z", "a<>b", "a & b", "a &", "a && b", "&\u00a0b", "&\x1fb", "&\x85"]
    values += ["".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 40))) for _ in range(150)]
    for v in values:
        yield f"escape {v!r}", lambda: str(markupsafe.escape(v)), lambda: str(port.escape(v))
        yield f"escape_silent {v!r}", lambda: str(markupsafe.escape_silent(v)), lambda: str(port.escape_silent(v))
        if isinstance(v, str):
            yield (f"striptags {v!r}", lambda: str(markupsafe.Markup(v).striptags()),
                   lambda: port.Markup(v).striptags())


def benches():
    page = '<li class="user"><a href="/u/17">Ann & Bob\'s page</a></li>\n' * 200
    names = [f"user {i} <{i}@host>" for i in range(500)]
    plain = "A sentence without any special characters in it. " * 400
    yield "Escape a 12 KB page", lambda: str(markupsafe.escape(page)), lambda: str(port.escape(page))
    yield ("Escape 500 short names", lambda: [str(markupsafe.escape(n)) for n in names],
           lambda: [str(port.escape(n)) for n in names])
    yield "Escape 20 KB without special characters", lambda: str(markupsafe.escape(plain)), lambda: str(port.escape(plain))
    yield ("Strip the tags of a 12 KB page", lambda: str(markupsafe.Markup(page).striptags()),
           lambda: port.Markup(page).striptags())
