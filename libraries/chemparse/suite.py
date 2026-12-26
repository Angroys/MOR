import random

import chemparse
import mor_ffi

port = mor_ffi.load("chemparse")

LIBRARY = {
    "topic": "science",
    "purpose": "Chemical formulas as amounts per element",
    "license": "MIT",
    "url": "https://github.com/gmboyer/chemparse",
    "covers": "`parse_formula` with fractions, exponents, charges, square brackets and nested parentheses",
    "limits": "No digits of other scripts, and at most 200 nested parentheses. Every error is a `ValueError`. "
              "The gain on long formulas comes mostly from not copying the rest of the text after each element.",
}

ELEMENTS = "H C N O F Na Mg Al Si P S Cl K Ca Fe Cu Zn Br Ag I Au Hg U".split()


def number(rng):
    return rng.choice(["", "", str(rng.randrange(1, 30)), f"{rng.random() * 9:.2f}", f".{rng.randrange(1, 9)}", "2e-1", "1E+2"])


def formula(rng, depth=0):
    out = ""
    for _ in range(rng.randrange(1, 6)):
        if depth < 3 and rng.random() < 0.25:
            a, b = rng.choice(["()", "()", "[]"])
            out += a + formula(rng, depth + 1) + b + number(rng)
        else:
            out += rng.choice(ELEMENTS) + number(rng)
    return out + (rng.choice(["+", "-", "+2", "-3", "++"]) if rng.random() < 0.1 else "")


def cases():
    rng = random.Random(1)
    texts = ["", "H", "CH4", "C1.5O3", "H2e-1O1e-1", "(CH3)2(CH2)4", "((CH3)2)3", "K4[Fe(SCN)6]", "C6H12O6", "CH3COOH", "Fe+3",
             "SO4-2", "Ca+C", "Caa", "CC", "ccc", "c2C", "++", "+C", "C+-", "(C)-2H", "(C)+2H", "(C)e5", "Ce5", "Ce+", "(C)1e999",
             "C1e999H1e-999", "C0", "()", "()3", "(C)\n2", "\nC", "C\nH", "C H", "C.5", "C.", "C5.H", "2H2O", "CuSO4*5H2O", "H₂O",
             "é", "N(H)a", "C(H2)3.5O", "(", ")", ")(", "(C))((H)", ")C(H)(", "(C))H(", "((C)", "[C)", "(C]2", "C()H", "Ce٣", "x" * 500,
             "C" * 300 + "H2", "(" * 30 + "C" + ")2" * 30, 5, 1.5, None, "C12345678901234567890.123456789", "C0.1C0.2C0.3"]
    texts += [formula(rng) for _ in range(250)]
    texts += ["".join(rng.choice("CHaeE+-.()[]129 \n") for _ in range(rng.randrange(1, 16))) for _ in range(400)]
    for t in texts:
        yield f"parse {str(t)[:40]!r}", lambda: chemparse.parse_formula(t), lambda: port.parse_formula(t)


def benches():
    rng = random.Random(2)
    simple = ["".join(rng.choice(ELEMENTS) + str(rng.randrange(1, 20)) for _ in range(rng.randrange(2, 6))) for _ in range(300)]
    groups = ["K4[Fe(SCN)6]", "(CH3)2(CH2)4", "Ca10(PO4)6(OH)2", "Al2(SO4)3(H2O)18", "Fe(C5H4P(C6H5)2)2"] * 40
    long = "".join(rng.choice(ELEMENTS) + str(rng.randrange(1, 20)) for _ in range(300))
    yield ("Parse 300 simple formulas", lambda: [chemparse.parse_formula(t) for t in simple],
           lambda: [port.parse_formula(t) for t in simple])
    yield ("Parse 200 formulas with groups", lambda: [chemparse.parse_formula(t) for t in groups],
           lambda: [port.parse_formula(t) for t in groups])
    yield "Parse one formula of 300 elements", lambda: chemparse.parse_formula(long), lambda: port.parse_formula(long)
