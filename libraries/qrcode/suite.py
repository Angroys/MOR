import random
import string

import qrcode

import mor_ffi

port = mor_ffi.load("qrcode")

LIBRARY = {
    "topic": "graphics",
    "purpose": "QR codes",
    "license": "BSD-3-Clause",
    "url": "https://github.com/lincolnloop/python-qrcode",
    "covers": "`QRCode` with `add_data`, `make`, `best_fit`, `get_matrix` and the options for version, error "
              "correction, mask and border",
    "limits": "Gives the matrix only: no images and no text output. `add_data` takes text and bytes, but no `QRData`.",
}


def run(module, parts, fit=True, start=None, **kw):
    code = module.QRCode(**kw)
    for data, optimize in parts:
        code.add_data(data, optimize)
    if start:
        code.best_fit(start)
    code.make(fit)
    return code.version, code.modules_count, code.get_matrix()


def pair(label, parts, **kw):
    return f"{label} {kw}", lambda: run(qrcode, parts, **kw), lambda: run(port, parts, **kw)


def text(rng, n):
    out = ""
    while len(out) < n:
        alphabet = rng.choice([string.digits, string.ascii_uppercase + "$%*+-./: ", string.printable, "é€😀\n"])
        out += "".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 30)))
    return out[:n]


def cases():
    rng = random.Random(1)
    for version in range(1, 41):
        kw = dict(version=version, error_correction=rng.randrange(4), border=rng.randrange(5))
        yield pair("every version", [(text(rng, 8), 20)], mask_pattern=version % 8, **kw)
    for i in range(110):
        parts = [(text(rng, rng.choice([1, 5, 19, 20, 21, 60, 150])), rng.choice([20, 20, 0, 1, 4, 7]))
                 for _ in range(rng.choice([1, 1, 1, 2, 3]))]
        kw = dict(error_correction=rng.randrange(4), border=rng.choice([0, 4]))
        if i % 10:
            kw["mask_pattern"] = rng.randrange(8)
        yield pair(f"text {i}", parts, **kw)
    for data in [b"", "", b"\0\xff", "123\n", "ABC\n", "\n", "12\n\n", 12345, 1.5, None, "0" * 20, "A" * 20 + "a", "1" * 21 + "\n"]:
        for optimize in (20, 0, 3):
            yield pair(f"{data!r} {optimize}", [(data, optimize)], mask_pattern=1)
    for size in (17, 18, 230, 231, 1367, 1368, 2953, 2954):
        yield pair(f"limit {size}", [(b"a" * size, 0)], error_correction=1, mask_pattern=0)
    for size in (41, 42, 552, 553, 7089, 7090):
        yield pair(f"numbers {size}", [("7" * size, 20)], error_correction=1, mask_pattern=0)
    yield pair("no data", [], mask_pattern=0)
    yield pair("too much for the version", [("x" * 50, 20)], version=1, fit=False)
    yield pair("grows", [("x" * 50, 20)], version=1, mask_pattern=2)
    yield pair("start", [("x", 20)], start=12, mask_pattern=2)
    for kw in [dict(version=0), dict(version=41), dict(version="x"), dict(mask_pattern=8), dict(mask_pattern=-1),
               dict(mask_pattern="1"), dict(box_size=0), dict(border=-1), dict(error_correction=4)]:
        yield pair("refused", [("abc", 20)], **kw)

    def again(module):
        code = module.QRCode(mask_pattern=0)
        code.add_data("abc")
        first = code.get_matrix()
        code.add_data("d" * 40)
        second = code.get_matrix()
        code.mask_pattern = 3
        third = code.get_matrix(), code.version
        code.clear()
        code.add_data("x")
        return first, second, third, code.version, code.get_matrix()
    yield "one object, more data", lambda: again(qrcode), lambda: again(port)


def benches():
    link = [("https://example.org/a/page?id=12345678901234567890", 20)]
    large = [("The quick brown fox jumps over the lazy dog. " * 20, 20)]
    yield "A link of 50 characters", lambda: run(qrcode, link), lambda: run(port, link)
    yield "A text of 900 characters", lambda: run(qrcode, large), lambda: run(port, large)
    yield ("One letter, with a given mask", lambda: run(qrcode, [("A", 20)], mask_pattern=0),
           lambda: run(port, [("A", 20)], mask_pattern=0))
