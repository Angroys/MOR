import random
import re

import braceexpand
import mor_ffi

port = mor_ffi.load("braceexpand")

LIBRARY = {
    "topic": "formats",
    "purpose": "Brace expansion as in Bash, such as `{1..3}` or `{a,b}`",
    "license": "MIT",
    "url": "https://github.com/trendels/braceexpand",
    "covers": "`braceexpand`, with and without `escape`",
    "limits": "The original makes one string after the other, and the port makes all of them at once, so taking only the "
              "first few of a very large expansion is slower. It refuses more than 20 million strings and numbers over "
              "18 digits.",
}


def cases():
    fixed = ["", "a", "{}", "{,}", "{a}", "{a,b}", "a{b,c}d{e,f}g", "{1..3}", "{3..1}", "{1..1}", "{01..10}", "{-01..10}",
             "{1..010}", "{-5..5..2}", "{5..-5..-3}", "{0..-0}", "{00..3}", "{1..9..0}", "{a..e}", "{e..a}", "{A..z..7}", "{z..A}",
             "{b..A}", "{A..A}", "{a..e..-2}", "{a..3}", "{1..b}", "{1..2..}", "{1..2..x}", "{1.2}", "{..}", "{", "}", "}{", "}{}",
             "}{{}", "{{}", "{a,b}}", "{a{b,c}", r"\{a,b}", r"{a\,b}", r"{a\,b,c}", "a\\", "{a,b\\}", "{a,b}\\", "\\\\{a,b}",
             "{1..3}\n", "{1..3\n}", "{a..c\n}", "a\\\nb", "{é,ü}ß", "{a,b}{c,d}{e,f}{1..4}",
             "{{1..3},{a..c}}", "{{a}}", "{{a,b}}", "x{a{1,2}b,c}y", "{-3..-1}", "{-1..-03}", "{0..0}", "{-0..3}", "{١..٣}"]
    rng = random.Random(4)
    tokens = ["{", "}", "{", "}", ",", ",", "..", "a", "b", "1", "3", "05", "-2", "\\", "é", "{1..3}", "{a,b}", "{c..a}", "\n", "z"]
    fixed += ["".join(rng.choice(tokens) for _ in range(rng.randrange(1, 14))) for _ in range(1500)]
    # Without the patterns that ask for a huge range, which would fill the memory.
    for p in [p for p in fixed if not re.search(r"\d{5}", p)]:
        for escape in (True, False):
            yield (f"{p!r} escape={escape}", lambda: list(braceexpand.braceexpand(p, escape)),
                   lambda: list(port.braceexpand(p, escape)))


def benches():
    hosts = "web{01..40}.{eu,us,ap}.example.org:{80,443}"
    yield "Expand 240 host names", lambda: list(braceexpand.braceexpand(hosts)), lambda: list(port.braceexpand(hosts))
    yield ("Expand 100,000 numbers", lambda: list(braceexpand.braceexpand("img{000001..100000}.png")),
           lambda: list(port.braceexpand("img{000001..100000}.png")))
    yield "Expand `a{b,c}`", lambda: list(braceexpand.braceexpand("a{b,c}")), lambda: list(port.braceexpand("a{b,c}"))
