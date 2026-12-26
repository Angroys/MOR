import io
import json
import random
import sys

import json5
import mor_ffi

port = mor_ffi.load("json5")

LIBRARY = {
    "topic": "formats",
    "purpose": "Reading JSON5, which is JSON with comments, names without quotes and trailing commas",
    "license": "Apache-2.0",
    "url": "https://github.com/dpranke/pyjson5",
    "covers": "`loads` and `load`, with `encoding`, `strict` and `allow_duplicate_keys`",
    "limits": "No `dumps`, no hooks and no `start` or `consume_trailing`. Escapes for surrogates, such as `\\ud83d`, and more than "
              "500 levels are refused. Error messages have no position. The original reads text with a general grammar engine, "
              "while the port reads each byte once and leaves the last step to Python's `json`, which is written in C.",
}

CONFIG = """// A usual settings file
{
    name: 'example', version: "1.2.3",
    /* numbers */
    port: 8080, mask: 0xFF, ratio: .5, big: 1e10, limit: +Infinity,
    list: [1, 2, 3, 'four', "five", null, true, false,],
    nested: { deep: { deeper: { 'quoted-key': 'line \\
continued', unicode: '\\u00e9\\x41' } } },
    empty: {}, none: [],
}
"""


def cases():
    rng = random.Random(21)
    texts = [CONFIG, "", " ", "null", "nullx", "true", "[]", "{}", "{,}", "[,]", "[1,]", "[1,,]", "{a:1,}", "{a:1,,}", "{1:2}", "{a 1}", "{'a':1}",
             "{a:1 b:2}", "[1 2]", "1", "01", "00", "0", "-0", "+0", "-0.0", "+1", "--1", "- 1", "1.", ".1", ".", "-.5", "1.e3", "1e", "1e+", "1E5", "1e-5",
             "1e400", "1_0", "0x", "0xG", "0xfg", "0x1F", "-0X1f", "+0xa", "0x" + "f" * 40, "9" * 40, "0x1.5", "Infinity", "-Infinity", "+Infinity",
             "NaN", "-NaN", "+NaN", "Infinityx", "infinity", "{Infinity:1}", "{null:1}", "{true:false}", "''", "'", "'a", "\"a'b\"", "'a\"b'",
             "'\\'\\\"\\\\'", "'\\b\\f\\n\\r\\t\\v\\0'", "'\\01'", "'\\1'", "'\\8'", "'\\a\\q\\é'", "'\\x4'", "'\\x41'", "'\\xzz'", "'\\u00e9'", "'\\u12'",
             "'\\ud83d'", "'\\ud83d\\ude00'", "'a\\\nb'", "'a\\\r\nb'", "'a\\\rb'", "'a\\\u2028b'", "'a\nb'", "'a\rb'", "'a\u2028b'", "'a\tb\0c\x7f'", "'\\",
             "'é日本😀'", "{é:1}", "{日本:1}", "{a\u0301:1}", "{\u0301a:1}", "{a\u200db:1}", "{a٣:1}", "{٣:1}", "{ª:1}", "{😀:1}", "{\\u0061:1}", "{\\u0031:1}",
             "{a\\u0020b:1}", "{\\x61:1}", "{\\ud800:1}", "{a-b:1}", "{a.b:1}", "{$:1,_:2}", "{a1:1}", "{a:1,a:2}", "{a:{b:1},a:3}", "// x\n1", "1 // x",
             "1 // x\u20282", "1 // x\u2028", "1 /* x", "/* x */ 1 /* y */", "/**/1", "/*/1", "1 / 2", "/", "1 #", "\ufeff1", "\u00a0\u3000\u16801\u2003",
             "\u200b1", "\x0b\x0c1", "\x1c1", "\x851", "1 2", "[" * 30 + "]" * 30, "[" * 600 + "]" * 600, "{a:[{b:[{}]}]}", "]", "{", "[", "[1", "{a:", "{a",
             "undefined", "None", "'\ud800'", b"{a: '\xc3\xa9'}", b"\xff", "\0"]
    texts += ["{%s: 1}" % chr(rng.randrange(128, 0x30000)) for _ in range(150)] + ["{a%s: 1}" % chr(rng.randrange(128, 0x3000)) for _ in range(150)]
    parts = ["{", "}", "[", "]", ",", ":", "a", "b1", "'x'", '"y"', "1", "-2.5", ".5", "5.", "0x1f", "null", "true", "NaN", " ", "\n", "// c\n", "/* d */",
             "\\", "'", "e", "+", "0"]
    texts += ["".join(rng.choice(parts) for _ in range(rng.randrange(1, 9))) for _ in range(1200)]
    texts += [make(rng, 4) for _ in range(150)]
    for _ in range(300):
        t = make(rng, 3)
        i = rng.randrange(len(t))
        texts.append(t[:i] + rng.choice(["", *parts]) + t[i + 1:])
    for t in texts:
        for options in ({}, {"strict": False}, {"allow_duplicate_keys": False}) if len(t) < 40 else ({},):
            yield f"{t[:100]!r} {options}", lambda: json5.loads(t, **options), lambda: port.loads(t, **options)
    yield "latin-1", lambda: json5.loads(b"'\xe9'", encoding="latin-1"), lambda: port.loads(b"'\xe9'", encoding="latin-1")
    yield "load", lambda: json5.load(io.StringIO(CONFIG)), lambda: port.load(io.StringIO(CONFIG))
    yield "a hook", lambda: json5.loads("1.5", parse_float=str), lambda: port.loads("1.5", parse_float=str)


def make(rng, depth):
    gap = lambda: rng.choice(["", "", " ", "\n", "/* c */", "// d\n", "\t"])
    kind = rng.randrange(8 if depth else 5)
    if kind == 0:
        return rng.choice(["null", "true", "false", "Infinity", "-Infinity", "NaN"])
    if kind == 1:
        return rng.choice([str(rng.randrange(-10**6, 10**20)), hex(rng.randrange(10**9)), repr(rng.uniform(-1e6, 1e6)), repr(rng.random() * 1e-9)])
    if kind < 5:
        q = rng.choice("'\"")
        return q + "".join(rng.choice(["a", "b", " ", "é", "\\n", "\\x41", "\\u20ac", "\\\n", "\\" + q, "\t", "😀"]) for _ in range(rng.randrange(12))) + q
    items = [make(rng, depth - 1) for _ in range(rng.randrange(5))]
    if kind == 5:
        items = [f"{rng.choice(['a', 'b', '$c', 'été', chr(39) + 'k l' + chr(39)])}{gap()}:{gap()}{x}" for x in items]
    body = f"{gap()},{gap()}".join(items) + ("," if items and rng.random() < 0.3 else "")
    return ("{%s%s%s}" if kind == 5 else "[%s%s%s]") % (gap(), body, gap())


def benches():
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 3000))
    plain = json.dumps([{"id": i, "name": f"user {i}", "tags": ["a", "b"], "score": i / 7} for i in range(60)])
    yield f"Read a settings file of {len(CONFIG)} characters", lambda: json5.loads(CONFIG), lambda: port.loads(CONFIG)
    yield f"Read {len(plain):,} characters of plain JSON", lambda: json5.loads(plain), lambda: port.loads(plain)
    yield "Read `{a: 1}`", lambda: json5.loads("{a: 1}"), lambda: port.loads("{a: 1}")
