import random

import mor_ffi
import smartypants

port = mor_ffi.load("smartypants")

LIBRARY = {
    "topic": "text",
    "purpose": "Curly quotes, dashes and ellipses for HTML text",
    "license": "BSD-3-Clause",
    "url": "https://github.com/justinmayer/smartypants.py",
    "covers": "`smartypants` with all options of `Attr`, the `convert_` functions and `process_escapes`",
    "limits": "The list of tags to skip can't be changed. When a quote stands next to a character that is not Latin, Greek, "
              "Cyrillic, Armenian, Hebrew, Chinese, Japanese, Korean or common punctuation, the port refuses the text.",
}
NAMES = ["convert_quotes", "convert_backticks", "convert_single_backticks", "convert_dashes", "convert_dashes_oldschool",
         "convert_dashes_oldschool_inverted", "convert_ellipses", "process_escapes"]
TEXTS = """"Isn't this fun?"|'Quoted' words|"'Quoted' words in a larger quote."|He said, '"Go"', and left|the '80s and '90s|in the1'80s
"foo" -- bar|'tis the season...|Fish 'n' chips|a . . . b . . ..|``quoted'' and `one'|\\"dumb\\" \\' \\. \\- \\` \\\\|x\\\\\\"y
<p>"She said 'no'," he wrote.</p>|<code>"x" -- y</code> "z"|<pre><code>"a"</pre>"b"</code>"c"|<PRE>'a'</pre>'b'|<preface>"q"
<!-- a "comment" -- here --> "b"|<!-- "plain" --> "b"|<!--->"x"-->|<a href="x>"y"|5'10" tall|"<b>bold</b>"|'<i>x</i>'
&quot;entity&quot;|--"dash"--|&mdash;"x" &nbsp;'y' &#8212;"z" &#x2013;'w'|"|'|" '|''|\"\"|'''|'a'b'c'|".\\Bfoo|'.\\Bfoo|<b>"</b>"|a"</b>"
\u00c9t\u00e9 "\u00e9t\u00e9" d'\u00e9t\u00e9|"\u4e2d\u6587"|\u201cx\u201d "y"\u2026|'s 'st dogs' cat's|\u0416"\u0416"\u0416|1912--2004 --- "x"|...\u00a0"x"\u00a0'y'|<""|a<b>|<!--x"|
<tt>'a'</tt>'b'|</code>"x"|<style>"a"</style>"b"|</|<>"x"|<script>'"'</script>""".replace("\n", "|").split("|")


def cases():
    rng = random.Random(1)
    A = smartypants.Attr
    attrs = [None, 0, A.q, A.b, A.B, A.q | A.B, A.d, A.D, A.i, A.D | A.i, A.e, A.w, A.q | A.w, A.set1 | A.u, A.set2 | A.h, A.set3 | A.s, 1023, 4, -1]
    pieces = ["'", '"', "'", '"', " ", " ", "a", "s", "80s", "word", "-", "--", "---", ".", "...", ". . .", "`", "``", "\\", "(", ")", ",", "&quot;",
              "<b>", "</b>", "<code>", "</code>", "<!--", "-->", "&nbsp;", "&mdash;", "&#8212;", "\u00e9", "\u00a0", "\u4e2d", "\u2014", "\n", "\t", "B", "<", ">", "7"]
    texts = TEXTS + ["".join(rng.choice(pieces) for _ in range(rng.randrange(1, 14))) for _ in range(1500)]
    texts += ["".join(rng.choice(pieces) for _ in range(300)) for _ in range(20)] + ["\u0e01\"\u0e01'\u0e02", "\ud800'"]
    for t in texts:
        yield f"{t[:40]!r}", lambda: smartypants.smartypants(t), lambda: port.smartypants(t)
        a = rng.choice(attrs)
        yield f"{a} {t[:40]!r}", lambda: smartypants.smartypants(t, a), lambda: port.smartypants(t, a)
        name = rng.choice(NAMES)
        yield f"{name} {t[:40]!r}", lambda: getattr(smartypants, name)(t), lambda: getattr(port, name)(t)
    for t in TEXTS:
        for a in attrs:
            yield f"{a} {t!r}", lambda: smartypants.smartypants(t, a), lambda: port.smartypants(t, a)
        for name in NAMES:
            yield f"{name} {t!r}", lambda: getattr(smartypants, name)(t), lambda: getattr(port, name)(t)
    for mode in (0, 1, 2, 3):
        t = "&#8216;a&#8217; &#8220;b&#8221; &#8211; &#8212; &#8230; &#1;"
        yield f"entities {mode}", lambda: smartypants.convert_entities(t, mode), lambda: port.convert_entities(t, mode)
    yield "no text", lambda: smartypants.smartypants(None), lambda: port.smartypants(None)


def benches():
    rng = random.Random(2)
    words = """the quick "brown" fox isn't over -- the lazy dog's house... and he said "it's 'fine' here" of course a in to with
        <b>bold</b> <a href="http://example.com/">link</a> <code>x = "y"</code> year 1980 (and so on)""".split(" ")
    page = "".join("<p>" + " ".join(rng.choice(words) for _ in range(60)) + "</p>\n" for _ in range(30))
    lines = [" ".join(rng.choice(words[:20]) for _ in range(10)) for _ in range(50)]
    yield f"A web page of {len(page) // 1000} KB", lambda: smartypants.smartypants(page), lambda: port.smartypants(page)
    yield ("50 short lines", lambda: [smartypants.smartypants(t) for t in lines],
           lambda: [port.smartypants(t) for t in lines])
