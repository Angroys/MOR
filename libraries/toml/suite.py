import datetime
import io
import random
import signal

import mor_ffi
import toml

port = mor_ffi.load("toml")

LIBRARY = {
    "topic": "formats",
    "purpose": "Reading TOML files",
    "license": "MIT",
    "url": "https://github.com/uiri/toml",
    "covers": "`loads` and `load`, with dates, inline tables and arrays of tables",
    "limits": "No `dumps`, no other decoders. It follows the original where that differs from the TOML standard, such as refusing arrays "
              "with mixed types. Keys without quotes that have letters outside ASCII, special Unicode spaces, surrogates, "
              "and hexadecimal numbers over 64 bits are refused. Error messages have no position.",
}

EXAMPLE = '''# A usual project file
title = "Example"
[project]
name = "demo"   # the name
version = "1.2.3"
keywords = ["one", "two, three", 'four']
numbers = [ 1, 2,
  3, # last
]
debug = true
ratio = 0.75
big = 1_000_000
mask = 0xff
[project.urls]
Homepage = "https://example.com/a#b"
"quoted key" = 'C:\\\\x'
site."google.com" = true
[tool.lint]
select = { a = 1, b = "x", c = [1, 2] }
text = """
First line \\
   joined
"second" line"""
raw = \'\'\'
no \\escape
\'\'\'
[owner]
born = 1979-05-27T07:32:00-08:00
day = 1979-05-27
at = 07:32:00
stamp = 1979-05-27T00:32:00.999999Z
[[item]]
id = 1
[[item.part]]
n = 1
[[item.part]]
n = 2
[[item]]
id = 2
'''


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, list):
        return [plain(v) for v in x]
    if isinstance(x, datetime.datetime) and x.tzinfo:
        return [type(x).__name__, str(x.replace(tzinfo=None)), x.tzinfo.tzname(None), str(x.tzinfo.utcoffset(None))]
    return [type(x).__name__, x] if isinstance(x, (datetime.date, datetime.time)) else x


def read(module, text):
    # The original never ends for some broken input, so it gets a time limit.
    def stop(*_):
        raise TimeoutError
    old = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, 1)
    try:
        return plain(module.loads(text))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


VALUES = ["1", "-1", "+1", "0", "-0", "01", "-01", "00", "1_000", "1__0", "_1", "1_", "1.5", "-1.5", "+1.5", "1.", ".5", "-.5", "1e5", "1E-5", "1.5e+3",
          "1e", "-0.0", "0.0", "1_0.5", "1_.5", "1._5", "1e1_0", "0x1F", "0xdead_beef", "0xg", "0o17", "0o8", "0b101", "0b2", "-0x10", "0x", "0XF",
          "0x" + "f" * 15, "0x" + "f" * 20, "9" * 30, "1e400", "-1e-400", "inf", "-inf", "+inf", "nan", "-nan", "Inf", "NAN", "infinity", "true", "false",
          "True", "FALSE", "truex", "x", "", "''", '""', "'a'", '"a"', "'a", '"a', "a'", "'a'b", "'a' 'b'", '"a" b', "'a\\'", '"a\\"', '"a\\\\"',
          '"\\"\\"x"', '"\\"\\""', '"\\b\\t\\n\\f\\r\\0\\"\\\\"', '"\\/"', '"\\a"', '"\\\\a"', '"\\u00e9"', '"\\u00E9x"', '"\\u12"', '"\\uzzzz"', '"\\ud800"',
          '"\\U0001F600"', '"\\U00110000"', '"\\U0000d800"', '"\\\\u00e9"', '"\\u005cn"', '"\\u005cx"', '"\\x41"', "'\\u00e9'", '"é"', "'日本'", '"a\tb"', "'\x01'",
          '"""a"""', "'''a'''", '"""a""b"""', '"""a', '""""a"""', '"""a""""', '""""""', "''''''", '"""\\"""', '"""a\\"""" ', "'''a\"b'''", '"it\'s"', "'say \"x\"'",
          "[]", "[ ]", "[1]", "[1,]", "[,]", "[1,,2]", "[1, 2, 3]", "[1, 1.5]", "['a', 'b']", "['a,b', \"c,d\"]", "['a', 1]", "[1, 'a']", "[[1, 2], [3]]",
          "[[1], ['a']]", "[[], []]", "[[[1]]]", "[1, [2]]", "[[1], 2]", "[true, false]", "['a]', 'b']", "['[a', 'b']", "[1", "1]", "[1]]", "['a'", "[{a = 1}]",
          "[{a = 1}, {b = 2}]", "[{a = 1, b = {c = 2}}, {d = '}'}]", "[ {a = 1} ]", "[{a = 1} {b = 1}]", '["a\\"b", "c"]', "[1979-05-27, 1979-05-28]", "[ 'é' ]",
          "{}", "{ }", "{a = 1}", "{a = 1, b = 2}", "{a = 1,}", "{a = 1, a = 2}", "{a = 'x,y', b = [1, 2]}", "{a = {b = 1}}", "{a}", "{a = }", "{a = x}", "{a.b = 1}",
          "{a = '''x}", "{a = 1", "{a = 1} x", "1979-05-27", "1979-5-27", "1979-02-29", "2000-02-29", "1900-02-29", "1979-13-01", "0000-01-01", "1979-05-27T07:32:00Z",
          "1979-05-27t07:32:00z", "1979-05-27 07:32:00", "1979-05-27T07:32:00", "1979-05-27T07:32:00.5", "1979-05-27T07:32:00.123456", "1979-05-27T07:32:00.1234567",
          "1979-05-27T07:32:00.123456789Z", "1979-05-27T07:32:00.5+01:30", "1979-05-27T07:32:00.5-01:30", "1979-05-27T07:32:00-08:00", "1979-05-27T07:32:00+8",
          "1979-05-27T07:32:00.x", "1979-05-27T07:32:00.", "1979-05-27T07:32:00.Z", "1979-05-27T24:00:00", "1979-05-27T07:60:00", "1979-05-27T07:32", "1979x05-27",
          "07:32:00", "07:32:00.5", "07:32:00.123", "07:32:00.1234567", "24:00:00", "07:32", "07:32:00x", "1 # c", "1#c", "'#' # '", "'a' # é", "a = 1", "'a' = 'b'", "1 = 2"]
KEYS = ["a", "b", "a.b", "a.b.c", "a . b", "'a'", '"a"', '"a.b"', "a.'b.c'", 'a."b"', "a.\"b c\".d", '"a\\nb"', '"a\\qb"', "a-b", "a_1", "1", "1.2", "a b", "a..b", ".a", "a.",
        "", "é", "a.é", "'é'", '""', "''", "a+", "\"a", "a'b", "a\t", " a", "a.b ", "\"=\"", "'='", "a.\"=\"", "\0d", '"\\0d"']
HEADS = ["[a]", "[b]", "[a.b]", "[a.b.c]", "[[a]]", "[[b]]", "[[a.b]]", "[[a.b.c]]", "[ a ]", "[a . b]", "['a']", '["a.b"]', "[a.'b.c']", '["a]"]', "[a", "[]", "[[]]", "[", "[[",
         "[a]]", "[[a]", "[a] # c", "[a] x", "[a.]", "[.a]", "[a..b]", "[é]", "['é']", "[a b]", "['a", '["a"b]', "['']", "[c.d]", "[c]", "{}", "{a = 1}", "{a = 1", "junk", "# a", ""]


def cases():
    rng = random.Random(27)
    texts = [EXAMPLE, EXAMPLE.replace("\n", "\r\n"), EXAMPLE.rstrip("\n"), "", "\n", "#", "# a", "a", "a =", "a = 1", "a = 1\r", "a\r= 1\n", "a = 1 b = 2", "a = '''\nx\n'''\n",
             'a = """x\\\n   y\n  z"""\n', 'a = """\\\n\n\n  x"""\n', 'a = """\n"a"\n"""\n', "a = '''\n\n'''\n", 'a = """x\n', "a = [\n1,\n2\n]\n", "a = [\n'x', # c\n'y'\n]\n",
             "a = [\n]\nb = 1\n", "a = [ '''x\ny''', 'z' ]\n", "a = ['x', '''y\nz''']\n", 'a = [\n"""x\ny""",\n]\n', "a = [ {b = 1},\n {b = 2} ]\n", "a = {b = 1,\n c = 2}\n",
             "a.b = 1\na.c = 2\n[a]\nd = 1\n", "[a.b]\n[a]\n[a.b.c]\n", "[a.b]\n[a]\n[a]\n", "[[a]]\n[a.b]\n[a.b]\n", "[[a]]\n[[a.b]]\n[[a.b]]\n[[a]]\n[[a.b]]\n",
             "a = 1\n[a]\n", "a = 1\n[a.b]\n", "a = 'x'\n[a.b]\n", "a = [1]\n[a.b]\n", "a = []\n[[a]]\n[a.b]\n", "[a.b]\n[[a]]\n", "a = [[1]]\n[[a.b]]\n", "[x.y]\n[z]\nx = 5\n[z.x]\n",
             "[x.y]\n[z]\nx = 5\n[z.x]\na = 1\n", b"a = '\xc3\xa9'", b"\xff", 5, None, "a = '\ud800'", "a =\u00a01", "a = '\u3000'", "\ufeffa = 1", "a = 1 # \u2028", "a = 'x' # 'y\n",
             "a = \"x\n\"", "a = 'x\n'", "'''a''' = 1", '"""a""" = 1', "a = 1\n\n\n[b]\n\n  c = 2\n\td = 3\n"]
    texts += [f"a = {v}{end}" for v in VALUES for end in ("\n", "")] + [f"a={v}\nb = 2" for v in VALUES]
    texts += [f"{k} = 1\n" for k in KEYS] + [f"{k}=1\n{k} = 2" for k in KEYS] + [f"{h}\nx = 1\n" for h in HEADS] + [f"{h}\n{g}\nx = 1\n" for h in HEADS for g in HEADS[:14]]
    for _ in range(1500):
        texts.append("".join(rng.choice(HEADS[:12]) + "\n" if rng.random() < 0.4 else f"{rng.choice(KEYS[:12])} = {rng.choice(VALUES[:3])}\n" for _ in range(rng.randrange(2, 9))))
    for _ in range(1500):
        texts.append("".join(f"{rng.choice(['x', 'y', 'z.w', 'v'])}{k} = {rng.choice(VALUES)}{rng.choice(['', '', ' # c'])}\n" for k in range(rng.randrange(1, 4))))
    for _ in range(1000):  # arrays and inline tables of any values
        body = rng.choice([", ", ",", ",\n ", " , "]).join(rng.choice(["", "", "b = ", "c = "]) + rng.choice(VALUES) for _ in range(rng.randrange(1, 4)))
        texts.append("a = " + rng.choice(["[%s]", "[%s]", "{b = %s}", "{%s}", "[{b = %s}]", "[ [%s] ]"]) % body + "\nz = 1\n")
    marks = ["'", '"', "'''", '"""', "\\", "\n", "[", "]", "{", "}", "=", ",", ".", "#", " ", "a", "1", "\r\n", "\r", "-", ":", "é"]
    for _ in range(4000):  # broken copies of a valid file
        at = rng.randrange(len(EXAMPLE) - 60)
        t = EXAMPLE if rng.random() < 0.3 else EXAMPLE[at:at + rng.randrange(20, 300)]
        for _ in range(rng.randrange(1, 4)):
            i = rng.randrange(len(t))
            t = t[:i] + rng.choice(marks) + t[i + rng.randrange(2):]
        texts.append(t)
    texts += ["".join(rng.choice(marks) for _ in range(rng.randrange(1, 12))) for _ in range(1500)]
    texts += ["a = " + "".join(rng.choice(marks) for _ in range(rng.randrange(1, 12))) for _ in range(2500)]
    for t in texts:
        yield f"{t!r:.300}", lambda: read(toml, t), lambda: read(port, t)
    yield "load", lambda: plain(toml.load(io.StringIO(EXAMPLE))), lambda: plain(port.load(io.StringIO(EXAMPLE)))
    yield "load a number", lambda: toml.load(5), lambda: port.load(5)


def benches():
    lock = "".join(f'[[package]]\nname = "package-{i}"\nversion = "{i}.2.0"\ndependencies = ["a", "b-{i}"]\noptional = false\n\n' for i in range(300))
    yield f"Read a project file of {len(EXAMPLE.splitlines())} lines", lambda: plain(toml.loads(EXAMPLE)), lambda: plain(port.loads(EXAMPLE))
    yield f"Read a lock file of {len(lock.splitlines()):,} lines", lambda: toml.loads(lock), lambda: port.loads(lock)
    yield "Read `a = 1`", lambda: toml.loads("a = 1"), lambda: port.loads("a = 1")
