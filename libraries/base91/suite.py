import random

import base91
import mor_ffi

port = mor_ffi.load("base91")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Binary data as text with 91 characters, shorter than Base64",
    "license": "BSD-3-Clause",
    "url": "https://github.com/aberaud/base91-python",
    "covers": "`encode` and `decode`, which skips characters outside the alphabet",
    "limits": "`encode` takes bytes or bytearray, and `decode` takes text.",
}


def cases():
    rng = random.Random(1)
    inputs = [b"", b"\0", b"\0" * 5, b"\xff" * 40, b"test", b"Hello World!", bytes(range(256)), rng.randbytes(5000)]
    inputs += [rng.randbytes(n % 60) for n in range(150)]
    for data in inputs:
        yield f"encode {data[:12]!r}", lambda: base91.encode(data), lambda: port.encode(data)
        text = base91.encode(data)
        yield f"decode {text[:12]!r}", lambda: base91.decode(text), lambda: port.decode(text)
    letters = "".join(base91.base91_alphabet) + "-' \\\n\t\0é漢😀\udc80"
    for n in range(120):
        text = "".join(rng.choice(letters) for _ in range(rng.randrange(1, 40)))
        yield f"decode {text[:12]!r}", lambda: base91.decode(text), lambda: port.decode(text)
    for bad in ["", "abc", 5, None, [], [1], bytearray(b"abc")]:
        yield f"encode {bad!r}", lambda: base91.encode(bad), lambda: port.encode(bad)
    for bad in [5, None, "", "-", b"abc"]:
        yield f"decode {bad!r}", lambda: base91.decode(bad), lambda: port.decode(bad)


def benches():
    rng = random.Random(2)
    data = rng.randbytes(10_000)
    text = base91.encode(data)
    keys = [rng.randbytes(32) for _ in range(300)]
    yield "Encode 10 KB", lambda: base91.encode(data), lambda: port.encode(data)
    yield "Decode 10 KB", lambda: base91.decode(text), lambda: port.decode(text)
    yield "Encode 300 keys of 32 bytes", lambda: [base91.encode(k) for k in keys], lambda: [port.encode(k) for k in keys]
