import random
import string

from barcode import codex, ean

import mor_ffi

port = mor_ffi.load("python-barcode")

LIBRARY = {
    "topic": "graphics",
    "purpose": "EAN, Code 39 and Code 128 barcodes",
    "license": "MIT",
    "url": "https://github.com/WhyNotHugo/python-barcode",
    "covers": "`EAN8`, `EAN13`, `EAN14`, `JAN`, `Code39`, `Code128` and `Gs1_128` with `build` and `to_ascii`",
    "limits": "Gives the bars only: no SVG or image files, and no writers. The original prepares a writer for every "
              "code, and the port does not, which is part of the gain. PZN, ISBN, ITF, UPC and Codabar are not "
              "included. Only the digits 0 to 9, and not those of other scripts.",
}
EANS = ["EAN8", "EAN13", "EAN14", "JAN", "EAN8_GUARD", "EAN13_GUARD"]


def pair(name, code, **kw):
    def show(module):
        bar = getattr(module, name)(code, **kw)
        return str(bar), bar.get_fullcode(), bar.build(), bar.build(), bar.to_ascii(), repr(bar)
    original = ean if name in EANS else codex
    return f"{name} {code!r} {kw}", lambda: show(original), lambda: show(port)


def cases():
    rng = random.Random(1)
    for i in range(60):
        code = "".join(rng.choice(string.digits) for _ in range(rng.choice([7, 8, 12, 13, 14, 20])))
        for name in EANS:
            yield pair(name, code)
            yield pair(name, code, no_checksum=True)
            yield pair(name, code, guardbar=i % 2 == 0)
        yield pair("JAN", rng.choice(["45", "49"]) + code)
    for bad in ["", "123", "12345a7", "1234567x", "123456789012x", "-12345678901", "é", " 45678901234"]:
        for name in EANS:
            yield pair(name, bad)
            yield pair(name, bad, no_checksum=True)
    allowed39 = string.digits + string.ascii_uppercase + "-. $/+%"
    for _ in range(120):
        code = "".join(rng.choice(allowed39) for _ in range(rng.randrange(0, 20)))
        yield pair("Code39", code)
        yield pair("Code39", code.lower(), add_checksum=False)
    for bad in ["a*b", "é", "a_b", "ß", "\n"]:
        yield pair("Code39", bad)
        yield pair("Code39", bad, add_checksum=False)
    mixes = [string.digits, string.digits * 8 + "aB", string.printable, string.digits * 9 + "\x01a\xf1",
             "\x00\x1f\n~`aZ_09\x7f\xf1\xf2\xf3\xf4", string.ascii_letters]
    for i in range(1200):
        code = "".join(rng.choice(mixes[i % 6]) for _ in range(rng.randrange(0, 25)))
        yield pair("Code128", code)
        yield pair("Gs1_128", code)
    for code in ["99", "9912", "100", "\xf1", "1\xf112", "12\xf134", "é", "€", "\x80", "a\xffb", "12345", "a1234", "a123"]:
        yield pair("Code128", code)
        yield pair("Gs1_128", code)


def benches():
    rng = random.Random(2)
    codes = ["".join(rng.choice(string.digits) for _ in range(12)) for _ in range(200)]
    texts = ["".join(rng.choice(string.ascii_uppercase + string.digits * 3) for _ in range(20)) for _ in range(100)]
    a, b = codex.Code128("A"), port.Code128("A")
    a.build(), b.build()
    yield "200 EAN-13 codes", lambda: [ean.EAN13(c).build() for c in codes], lambda: [port.EAN13(c).build() for c in codes]
    yield ("100 Code 128 codes of 20 characters", lambda: [codex.Code128(c).build() for c in texts],
           lambda: [port.Code128(c).build() for c in texts])
    yield ("100 Code 39 codes of 20 characters", lambda: [codex.Code39(c).build() for c in texts],
           lambda: [port.Code39(c).build() for c in texts])
    yield "Bars of one letter in Code 128", lambda: a.build(), lambda: b.build()
