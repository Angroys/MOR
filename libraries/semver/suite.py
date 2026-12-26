import random

import mor_ffi
from semver import Version

port = mor_ffi.load("semver")

LIBRARY = {
    "topic": "formats",
    "purpose": "Semantic version numbers",
    "license": "BSD-3-Clause",
    "url": "https://github.com/python-semver/python-semver",
    "covers": "`Version`: `parse`, `is_valid`, `compare`, `match`, the operators, the `bump_` methods and `finalize_version`",
    "limits": "No `next_version`, `replace`, `is_compatible` or index access, and none of the older functions such as "
              "`semver.compare`. `Version(...)` refuses parts that are not valid in a version, which the original accepts. "
              "`==` only compares with another `Version`.",
}


def made(rng):
    def ident():
        return rng.choice(["alpha", "beta", "rc", "0", "1", "2", "10", "a-b", "x7", "-", "007", "9", "99", "Z", "rc9", ""][:rng.choice([10, 14, 15])])
    v = ".".join(str(rng.choice([0, 1, 2, 9, 10, 99, 12345678901234567890])) for _ in range(rng.choice([3, 3, 3, 3, 2, 1, 4])))
    if rng.random() < .6:
        v += "-" + ".".join(ident() for _ in range(rng.randrange(1, 4)))
    if rng.random() < .4:
        v += "+" + ".".join(ident() for _ in range(rng.randrange(1, 4)))
    return v


def cases():
    rng = random.Random(5)
    texts = ["1.2.3", "", "v1.2.3", "1.2.3 ", "1.2.3\n", "01.2.3", "1.2.3-é", "١.٢.٣", "1.2.3-0a", "1.2.3-0", "1.2.3--", "1.2.3+-.0",
             "1.2.3-a+b+c", b"1.0.0", b"\xff", None, 5, "9" * 251 + ".0.0", "9" * 252 + ".0.0", "9" * 249 + ".0.9", "1.0.0-" + "9" * 249,
             "1." + "1" * 252 + ".9"]
    texts += [made(rng) for _ in range(250)]
    valid = [t for t in texts if t is not None and t != 5 and Version.is_valid(t)]
    for t in texts:
        yield f"parse {t!r}", lambda: Version.parse(t).to_tuple(), lambda: port.Version.parse(t).to_tuple()
        yield f"optional {t!r}", lambda: str(Version.parse(t, True)), lambda: str(port.Version.parse(t, True))
        yield f"is_valid {t!r}", lambda: Version.is_valid(t), lambda: port.Version.is_valid(t)
    for t in valid:
        a, b = Version.parse(t), port.Version.parse(t)
        yield f"repr {t!r}", lambda: repr(a), lambda: repr(b)
        for method in ("bump_major", "bump_minor", "bump_patch", "bump_prerelease", "bump_build", "finalize_version"):
            yield f"{method} {t!r}", lambda: str(getattr(a, method)()), lambda: str(getattr(b, method)())
        for token in ("", None, "beta", "a.b", "a_b", "01", 5):
            yield (f"bump_prerelease {t!r} {token!r}", lambda: str(a.bump_prerelease(token, True)),
                   lambda: str(b.bump_prerelease(token, True)))
            yield f"bump_build {t!r} {token!r}", lambda: str(a.bump_build(token)), lambda: str(b.bump_build(token))
        other = rng.choice(valid)
        yield f"{t!r} against {other!r}", lambda: a.compare(other), lambda: b.compare(other)
        text = other.decode() if isinstance(other, bytes) else other
        for op in (">", "<=", "==", "!=", "", "~", "="):
            yield f"{t!r} match {op}{text}", lambda: a.match(op + text), lambda: b.match(op + text)
    for _ in range(20):
        some = rng.sample(valid, 60)
        yield ("sort 60", lambda: [str(v) for v in sorted(map(Version.parse, some))],
               lambda: [str(v) for v in sorted(map(port.Version.parse, some))])


def benches():
    rng = random.Random(6)
    tags = [f"{rng.randrange(20)}.{rng.randrange(30)}.{rng.randrange(40)}" + rng.choice(["", "", f"-rc.{rng.randrange(9)}", "-beta+exp.5"])
            for _ in range(1000)]
    one, two = Version.parse("1.2.3-rc.1"), Version.parse("1.2.3-rc.2")
    three, four = port.Version.parse("1.2.3-rc.1"), port.Version.parse("1.2.3-rc.2")
    yield ("Parse and sort 1,000 tags", lambda: [str(v) for v in sorted(map(Version.parse, tags))],
           lambda: [str(v) for v in sorted(map(port.Version.parse, tags))])
    yield ("Parse 1,000 tags and read all parts", lambda: [Version.parse(t).to_tuple() for t in tags],
           lambda: [port.Version.parse(t).to_tuple() for t in tags])
    yield "Compare two versions", lambda: one < two, lambda: three < four
    yield "Bump a prerelease", lambda: str(one.bump_prerelease()), lambda: str(three.bump_prerelease())
