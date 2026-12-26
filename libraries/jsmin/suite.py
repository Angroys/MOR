import io
import random

import jsmin
import mor_ffi

port = mor_ffi.load("jsmin")

LIBRARY = {
    "topic": "formats",
    "purpose": "Making JavaScript files smaller",
    "license": "MIT",
    "url": "https://github.com/tikitu/jsmin",
    "covers": "`jsmin`, also with `quote_chars`",
    "limits": "No `JavascriptMinify` class for streams. A block comment without an end raises an error, where the original "
              "never returns.",
}

SAMPLE = r"""
/*! Library v1.2 | MIT */
/**
 * Adds things.
 */
(function (window, undefined) {
    'use strict';
    var cache = {}, re = /[\/"']+\s*$/gi;   // a pattern

    function add(a, b) {
        if (typeof a === "undefined") {
            return /ab+c/.test(b) ? a + +b : a - -b;
        }
        for (var i = 0, n = b.length; i < n; i++) {
            cache[i] = `item ${ b[i] }`;
        }
        return a / b;
    }

    window.add = add
    var text = "it's \"quoted\" // not a comment";
    var other = 'say "hi" /* neither */';
})(window);
"""


def cases():
    fixed = ["", " ", "a", "//", "// x", "a//x\nb", "/* a */", "/*! a */b", "a/**/b", "a / b", "a = /x/g", "return  /x/",
             "return'x'/y/", "rreturn /x/", "'open", "'a\\'b'", "'a\\\\'b'", '"" + ""', "a\r\nb", "a\n\n\nb", "x\n+y", "a + ++b",
             "a - - b", "var é = 1;\nü = 2", "/[/]/", "a = /[/]/ ; b", "a = /[]/]/", "a = /\\", "`a  b`", "\ud800", "/*/ a */b",
             "return\n/x/", "return /* c */ /x/", "a\\ b", SAMPLE]
    rng = random.Random(3)
    tokens = ["a", "b1", "return", "'", '"', "'x y'", '"//"', "/", "//", "/*", "*/", "/* c */", "/*! k */", "\n", "\r\n", " ", "  ",
              "\t", "+", "-", "=", "(", ")", "{", "}", "[", "]", ";", ",", "\\", "é", "re", "turn", "/x/", "!", "?", "`", "$", "\x7f"]
    made = ["".join(rng.choice(tokens) for _ in range(rng.randrange(1, 25))) for _ in range(1500)]
    for text in fixed + made:
        yield repr(text), lambda: original(text), lambda: port.jsmin(text)
    for text in fixed + made[:300]:
        yield (f"backquotes {text!r}", lambda: original(text, quote_chars="'\"`"),
               lambda: port.jsmin(text, quote_chars="'\"`"))


class Reader(io.StringIO):
    """Stops the original where it would read past the end forever."""
    empty = 0

    def read(self, n=-1):
        text = super().read(n)
        self.empty = 0 if text else self.empty + 1
        if self.empty > 100:
            raise ValueError("endless")
        return text


def original(text, **options):
    out = io.StringIO()
    jsmin.JavascriptMinify(Reader(text), out, **options).minify()
    return out.getvalue()


def benches():
    large = SAMPLE * 40
    yield "Minify a 32 KB script", lambda: jsmin.jsmin(large), lambda: port.jsmin(large)
    yield "Minify one short line", lambda: jsmin.jsmin("var a = b + c; // sum"), lambda: port.jsmin("var a = b + c; // sum")
