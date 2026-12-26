import random

import mor_ffi
import uritemplate

port = mor_ffi.load("uritemplate")

LIBRARY = {
    "topic": "formats",
    "purpose": "URI templates of RFC 6570, filled with values",
    "license": "BSD-3-Clause or Apache-2.0",
    "url": "https://github.com/python-hyper/uritemplate",
    "covers": "`expand`, `partial`, `variables` and `URITemplate`, with all operators, prefixes, defaults and lists of pairs",
    "limits": "Values must be plain Python types: text, numbers below 2^60, booleans, None, lists, tuples and dictionaries with "
              "text as keys. Lists inside lists, bytes and lone surrogates are not covered. `variables` returns a list instead "
              "of an ordered set, and there are no `URIVariable` objects.",
}

VALUES = {
    "count": ["one", "two", "three"], "dom": ["example", "com"], "dub": "me/too", "hello": "Hello World!", "half": "50%", "var": "value", "who": "fred",
    "base": "http://example.com/home/", "path": "/foo/bar", "list": ["red", "green", "blue"], "keys": {"semi": ";", "dot": ".", "comma": ","}, "v": "6",
    "x": "1024", "y": 768, "empty": "", "empty_keys": {}, "empty_list": [], "undef": None, "zero": 0, "no": False, "yes": True, "f": 1.5, "g": 1e16, "h": 1e-7,
    "z": 0.0, "big": 10 ** 12, "neg": -10 ** 15, "minus": -5, "uni": "héllo wörld 日本🙂", "esc": "a%20b c", "esc2": "100%zz é", "pairs": [("b", 1), ("a", None)],
    "tuple": ("a", None, 2), "nones": [None], "nonekeys": {"a": None}, "ints": [1, 2.5, True], "pair": ("a", "b"), "ukeys": {"é": 1, "a b": "ü&", "Z": ""},
}
OPERATORS = ["", "", "", "+", "#", ".", "/", ";", "?", "&", "=", ",", "!", "@", "|"]
URLS = [("https://api.example.com/repos{/owner,repo}/issues{/number}{?state,labels,page,per_page}",
         {"owner": "octo-org", "repo": "hello-world", "state": "open", "labels": ["bug", "help wanted"], "page": 2, "per_page": 100}),
        ("https://api.example.com/users{/user}/gists{/gist_id}", {"user": "monalisa"}),
        ("https://uploads.example.com/repos/{owner}/{repo}/releases/{id}/assets{?name,label}", {"owner": "octo-org", "repo": "hello-world", "id": 1234567, "name": "app v1.zip"}),
        ("https://search.example.com/{lang}/find{?q,filters*,page}{#section}", {"lang": "en", "q": "blood & python", "filters": {"year": 2024, "type": "article"}, "section": "top"})]


def _template(rng):
    out = ""
    for _ in range(rng.randrange(1, 4)):
        out += rng.choice(["", "/", "http://example.com/", "é", "}", "{}", "?a=b", "{"] if rng.random() < 0.3 else ["", "/", "x"])
        parts = []
        for _ in range(rng.choice([1, 1, 2, 3])):
            name = rng.choice(list(VALUES) + ["missing"])
            name += rng.choice(["", "", "", "*", ":3", ":1", ":30", ":3*", ":0", ":-2", "*:3"]) if rng.random() < 0.8 else rng.choice([":x", ":", "**", ": 2", ":1_0", ":1__0", ":+2", ":-9"])
            parts.append(name + rng.choice(["", "", "", "", "=", "=dflt", "=a b", "=é=x"]))
        out += "{" + rng.choice(OPERATORS) + ",".join(parts) + "}"
    return out


def cases():
    rng = random.Random(1)
    fixed = ["", "abc", "{", "}", "{}", "{}x}", "{{var}}", "{a{b}", "{var", "{,}", "{?}", "{?,x}", "{var\n}", "{é}", "{:3}", "{*}", "{+half}", "{#esc}", "{+esc2}", "x" * 10000 + "{uni}"]
    for text in fixed + [_template(rng) for _ in range(900)]:
        yield f"expand {text[:80]!r}", lambda: uritemplate.expand(text, VALUES), lambda: port.expand(text, VALUES)
        some = {k: v for k, v in VALUES.items() if rng.random() < 0.5}
        yield f"partial {text[:80]!r}", lambda: str(uritemplate.partial(text, some)), lambda: str(port.partial(text, some))
        yield f"variables {text[:80]!r}", lambda: list(uritemplate.variables(text)), lambda: port.variables(text)
    for op in OPERATORS[2:]:
        for name in VALUES:
            text = "{" + op + name + "}{" + op + name + "*}"
            yield f"expand {text}", lambda: uritemplate.expand(text, VALUES), lambda: port.expand(text, VALUES)
    yield "keywords", lambda: uritemplate.expand("{a}{b}", {"a": 1}, a=2, b="ü"), lambda: port.expand("{a}{b}", {"a": 1}, a=2, b="ü")
    yield "no values", lambda: uritemplate.expand("x{a}{b=2}"), lambda: port.expand("x{a}{b=2}")
    for value in [[[1]], b"raw", {1: 2}, 2 ** 70, "\ud800", {1, 2}, 1 + 2j, "a" * 100000]:
        yield f"value {str(value)[:20]!a}", lambda: uritemplate.expand("{?a}", a=value), lambda: port.expand("{?a}", a=value)
    for url, values in URLS:
        yield f"url {url}", lambda: uritemplate.expand(url, values), lambda: port.expand(url, values)


def benches():
    yield ("Fill 4 templates of a web API", lambda: [uritemplate.expand(u, v) for u, v in URLS], lambda: [port.expand(u, v) for u, v in URLS])
    original, ported = uritemplate.URITemplate(URLS[0][0]), port.URITemplate(URLS[0][0])
    pages = [{"owner": "octo-org", "repo": "hello-world", "state": "open", "page": n} for n in range(100)]
    yield ("Fill one parsed template 100 times", lambda: [original.expand(p) for p in pages], lambda: [ported.expand(p) for p in pages])
    yield ("Names of the variables in 4 templates", lambda: [list(uritemplate.variables(u)) for u, _ in URLS], lambda: [port.variables(u) for u, _ in URLS])
