import random

import base45
import mor_ffi

port = mor_ffi.load("base45")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Base45 text, as in the QR codes of health certificates",
    "license": "BSD-2-Clause",
    "url": "https://github.com/kirei/python-base45",
    "covers": "`b45encode` and `b45decode`, which is the whole library",
    "limits": "Input for `b45encode` must be bytes, a bytearray or a memoryview, not a list of numbers.",
}


def cases():
    rng = random.Random(1)
    inputs = [b"", b"\0", b"\xff\xff", b"AB", b"Hello!!", b"base-45", bytes(range(256))]
    inputs += [rng.randbytes(rng.randrange(1, 120)) for _ in range(100)]
    for data in inputs:
        yield f"encode {data[:12]!r}", lambda: base45.b45encode(data), lambda: port.b45encode(data)
        text = base45.b45encode(data)
        yield f"decode {text[:12]!r}", lambda: base45.b45decode(text), lambda: port.b45decode(text)
        text = text.decode() + "\n"
        yield f"decode {text[:12]!r}", lambda: base45.b45decode(text), lambda: port.b45decode(text)
    yield "bytearray", lambda: base45.b45encode(bytearray(b"abc")), lambda: port.b45encode(bytearray(b"abc"))
    for bad in ["A", "GGW", "::", ":::", "abc", "é00", "BB8\n0", b"\xff\xfe\xfd", b"BB8\r\n", None, 5, bytearray(b"BB8")]:
        yield f"decode {bad!r}", lambda: base45.b45decode(bad), lambda: port.b45decode(bad)
    yield "encode text", lambda: base45.b45encode("abc"), lambda: port.b45encode("abc")
    for _ in range(100):
        text = "".join(rng.choice(base45.BASE45_CHARSET) for _ in range(rng.randrange(1, 9)))
        yield f"decode {text!r}", lambda: base45.b45decode(text), lambda: port.b45decode(text)


def benches():
    rng = random.Random(2)
    data = rng.randbytes(500)
    text = base45.b45encode(data)
    small = b"hello world"
    yield "Encode 500 bytes, one QR code", lambda: base45.b45encode(data), lambda: port.b45encode(data)
    yield "Decode 500 bytes", lambda: base45.b45decode(text), lambda: port.b45decode(text)
    yield "Encode 11 bytes", lambda: base45.b45encode(small), lambda: port.b45encode(small)
