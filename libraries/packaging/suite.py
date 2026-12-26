import random

import mor_ffi
from packaging import utils, version

port = mor_ffi.load("packaging")

LIBRARY = {
    "topic": "formats",
    "purpose": "Python package versions and names",
    "license": "Apache-2.0 OR BSD-2-Clause",
    "url": "https://github.com/pypa/packaging",
    "covers": "`Version`, `parse`, `canonicalize_version` and `canonicalize_name`",
    "limits": "No specifiers such as `>=1.0`, no requirements, markers or tags. Versions over 4,000 characters are refused. "
              "Sorting compares a prepared key, as the original does. Plain versions and "
              "names are slower than in the original, because the call from Python costs more than the work.",
}

FIELDS = ("epoch", "release", "pre", "post", "dev", "local", "public", "base_version", "is_prerelease", "is_postrelease",
          "is_devrelease", "major", "minor", "micro")


def made(rng):
    pick = rng.choice
    number = lambda: pick(["", "0", "1", "2", "10", "007", "99999999999999999999"])
    sep = lambda: pick(["", "", ".", "-", "_"])
    v = pick(["", "", "", "v", "V", " "]) + pick(["", "", "", "0!", "1!", "02!"])
    v += ".".join(pick(["0", "1", "2", "10", "00", "2024"]) for _ in range(rng.randrange(1, 5)))
    if rng.random() < .45:
        v += sep() + pick(["a", "b", "rc", "c", "alpha", "beta", "pre", "preview", "ALPHA", "Rc"]) + sep() + number()
    if rng.random() < .35:
        v += pick([sep() + pick(["post", "rev", "r", "POST"]) + sep() + number(), "-" + number()])
    if rng.random() < .35:
        v += sep() + pick(["dev", "DEV"]) + sep() + number()
    if rng.random() < .3:
        v += "+" + "".join(pick(["abc", "1", "007", "Ubuntu", "x1", ".", "-", "_"]) for _ in range(rng.randrange(1, 6)))
    return v + pick(["", "", "", " ", "\n", "\u3000"])


def cases():
    rng = random.Random(7)
    texts = ["", "1", "1.0", "1.", ".1", "1..2", "1.0.0", "0", "0.0", "٣.1", "1.0é", "1.0ſ", "1.0po\u017ft1", None, 1.0, "1.0-", "1.0a-",
             "1.0a--1", "1.0a.dev1", "1.0-1-1", "1.0-1.post2", " 1.0", "1 .0", "1.0\x1c", "french toast", "1.0+a+b", "1.0+", "1!", "!1",
             "1.0rc1.post2.dev3+x.4", "9" * 300]
    texts += [made(rng) for _ in range(900)]
    good = []
    for t in texts:
        yield f"str {t!r}", lambda: str(version.Version(t)), lambda: str(port.Version(t))
        if isinstance(t, str):
            for strip in (True, False):
                yield (f"canonicalize {t!r} {strip}", lambda: utils.canonicalize_version(t, strip_trailing_zero=strip),
                       lambda: port.canonicalize_version(t, strip_trailing_zero=strip))
        try:
            a = version.Version(t)
        except version.InvalidVersion:
            continue
        good.append(t)
        yield (f"parts {t!r}", lambda: [getattr(a, f) for f in FIELDS], lambda: [getattr(port.Version(t), f) for f in FIELDS])
    for _ in range(1500):
        s, t = rng.choice(good), rng.choice(good)
        ops = lambda a, b: [a < b, a <= b, a == b, a != b, a > b, a >= b]
        yield (f"{s!r} against {t!r}", lambda: ops(version.parse(s), version.parse(t)), lambda: ops(port.parse(s), port.parse(t)))
    names = ["Django", "oslo.concurrency", "a__b--c..d", "-x-", "", "x", "_", "Ä", "a b", "A.B_c", "x\n"]
    names += ["".join(rng.choice("aZ09-_. ") for _ in range(rng.randrange(1, 10))) for _ in range(200)]
    for n in names:
        for validate in (False, True):
            yield (f"name {n!r} {validate}", lambda: utils.canonicalize_name(n, validate=validate),
                   lambda: port.canonicalize_name(n, validate=validate))


def benches():
    rng = random.Random(8)
    plain = [f"{rng.randrange(9)}.{rng.randrange(30)}.{rng.randrange(30)}" for _ in range(1000)]
    mixed = [v + rng.choice(["", "rc1", ".post2", "a3.dev4", "-beta.2", "+local.5"]) for v in plain]
    names = [f"Some_Package.name{i}" for i in range(1000)]
    yield ("Parse and sort 1,000 mixed versions", lambda: [str(v) for v in sorted(map(version.Version, mixed))],
           lambda: [str(v) for v in sorted(map(port.Version, mixed))])
    yield ("Parse and sort 1,000 plain versions such as 1.2.3", lambda: [str(v) for v in sorted(map(version.Version, plain))],
           lambda: [str(v) for v in sorted(map(port.Version, plain))])
    yield "Normalize 1,000 names", lambda: [utils.canonicalize_name(n) for n in names], lambda: [port.canonicalize_name(n) for n in names]
