import decimal
import random

import logfmt
import mor_ffi

port = mor_ffi.load("logfmt")

LIBRARY = {
    "topic": "formats",
    "purpose": "Log lines of key=value pairs, read and written",
    "license": "MIT",
    "url": "https://github.com/jkakar/logfmt-python",
    "covers": "`parse` and `format`, with the original's treatment of quotes, flags without a value and broken lines",
    "limits": "`parse` reads a stream in blocks of 512 lines, so it does not suit following a log that is still being "
              "written. Lines must be text, not bytes. Numbers other than small integers and floats, and objects, are "
              "turned into text by Python. There is no `LogfmtFormatter`, which fails in the original too. The original "
              "collects each word in a tuple that it copies for every character, and part of the gain comes from "
              "not doing that.",
}

WORDS = ["at", "level", "info", "path", "/api/v1/users", "méthode", "日本", "status", "200", "x-y", "a.b", "\x85", "\u2003z\u2003",
         "\\", "\\n", "é", "🙂", "\x7f", "'", "\xa0"]


def _requests(rng, count):
    return [f'time=2024-03-{rng.randrange(10, 29)}T12:{rng.randrange(10, 60)}:07Z level={rng.choice(["info", "warn", "error"])} '
            f'method={rng.choice(["GET", "POST"])} path=/api/v1/orders/{rng.randrange(10 ** 6)} host=app-{rng.randrange(20)}.example.com '
            f'status={rng.choice([200, 404, 500])} duration={rng.randrange(900)}ms cached msg="request finished in worker {rng.randrange(64)}"\n'
            for _ in range(count)]


def _records(rng, count):
    return [{"level": rng.choice(["info", "warn"]), "msg": f'user "{rng.randrange(999)}" signed in', "id": rng.randrange(10 ** 6),
             "took": rng.randrange(10 ** 5) / 1000, "ok": rng.random() < 0.9, "error": None, "path": "/login"} for _ in range(count)]


def cases():
    rng = random.Random(1)
    lines = ["", "a", "ab", "a=", "a==", "a=1", "a=1 b==", "a=1 b= ", "a=1 b= c", 'a="', 'a=""', 'a="x', 'a="x" b', 'a="x\\"y"', 'a="x\\ny" b="\\""',
             'a="x\\\\" b=2"', "=", '"', "= =", '"a"=1', "é", "日本", "日", "🙂", "🙂=1", "\x85=1", "\u2003a\u2003=1", "\x85\xa0 b=1", "a=\x85",
             "a=1 a=2 b=3 a", "a\tb\nc=1\n", "a\0b=1", "foo=bar a=14 baz=\"hello kitty\" cool%story=bro f %^asdf", "x" * 5000 + "=" + "y" * 5000,
             'k="' + "z" * 70000 + '"', "\ud800=1"]
    for _ in range(300):
        lines.append("".join(rng.choice(WORDS + ["=", "=", "=", '"', '"', " ", " "]) for _ in range(rng.randrange(1, 25))))
    lines += _requests(rng, 20)
    for line in lines:
        yield f"parse {line[:40]!r}", lambda: list(logfmt.parse([line])), lambda: list(port.parse([line]))
    yield "parse all", lambda: list(logfmt.parse(lines)), lambda: list(port.parse(lines))
    yield "parse a generator", lambda: list(logfmt.parse(x for x in lines * 3)), lambda: list(port.parse(x for x in lines * 3))
    yield "parse a string", lambda: list(logfmt.parse("ab")), lambda: list(port.parse("ab"))
    yield "parse a number", lambda: list(logfmt.parse([5])), lambda: list(port.parse([5]))
    yield "parse no list", lambda: list(logfmt.parse(5)), lambda: list(port.parse(5))
    values = [None, True, False, 0, -7, 2 ** 31, -2 ** 31, 10 ** 30, 1.0, 0.1, 1e16, 1e15, 1e-5, 123456789e-15, 1e300, -0.0, -2.5e-9, float("inf"),
              float("-inf"), float("nan"), "", "a b", 'say "hi"', "\\", "é\n", [1, "a"], {"b": 2}, (1,), b"raw", 1 + 2j, decimal.Decimal("1.50")]
    for value in values:
        yield f"format {value!r:.40}", lambda: list(logfmt.format({"key": value})), lambda: list(port.format({"key": value}))
    for bits in range(150):
        value = rng.uniform(-1, 1) * 10 ** rng.randrange(-30, 30)
        yield f"format {value!r}", lambda: list(logfmt.format({"key": value})), lambda: list(port.format({"key": value}))
    for _ in range(100):
        dicts = [{rng.choice(WORDS): rng.choice(values) for _ in range(rng.randrange(6))} for _ in range(rng.randrange(5))]
        yield f"format {str(dicts)[:40]}", lambda: list(logfmt.format(*dicts)), lambda: list(port.format(*dicts))
    yield "format other keys", lambda: list(logfmt.format({1: 2, None: 3})), lambda: list(port.format({1: 2, None: 3}))
    yield "format a list", lambda: list(logfmt.format([1])), lambda: list(port.format([1]))


def benches():
    rng = random.Random(2)
    lines, records = _requests(rng, 1000), _records(rng, 1000)
    yield ("Parse 1,000 request log lines", lambda: list(logfmt.parse(lines)), lambda: list(port.parse(lines)))
    yield ("Format 1,000 records", lambda: list(logfmt.format(*records)), lambda: list(port.format(*records)))
    yield ("Parse one line", lambda: list(logfmt.parse(lines[:1])), lambda: list(port.parse(lines[:1])))
