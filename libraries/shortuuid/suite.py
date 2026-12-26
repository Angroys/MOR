import random
import string
import uuid

import mor_ffi
import shortuuid

port = mor_ffi.load("shortuuid")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Short, readable text for UUIDs",
    "license": "BSD-3-Clause",
    "url": "https://github.com/skorokithakis/shortuuid",
    "covers": "The `ShortUUID` class and the functions of the module. `encode` and `decode` run in Blood",
    "limits": "ASCII alphabets only. Random numbers and new UUIDs still come from Python. No Django field and no command "
              "line tool.",
}


def cases():
    rng = random.Random(1)
    ids = [uuid.UUID(int=0), uuid.UUID(int=1), uuid.UUID(int=2**128 - 1), uuid.UUID(int=57)]
    ids += [uuid.UUID(int=rng.getrandbits(rng.choice([128, 128, 128, 60, 100]))) for _ in range(100)]
    alphabets = [None, "01", "0123456789abcdef", string.printable, "zyx", "aab"]
    pairs = [(shortuuid.ShortUUID(a), port.ShortUUID(a), a) for a in alphabets]
    for i, u in enumerate(ids):
        yield f"encode {u}", lambda: shortuuid.encode(u), lambda: port.encode(u)
        a, b, name = pairs[i % len(pairs)]
        pad = rng.choice([None, 0, -1, 5, 22, 30, 200])
        yield f"encode {u} {name!r} {pad}", lambda: a.encode(u, pad), lambda: b.encode(u, pad)
        text = a.encode(u)
        yield f"decode {text!r}", lambda: a.decode(text), lambda: b.decode(text)
        yield f"decode legacy {text!r}", lambda: a.decode(text, legacy=True), lambda: b.decode(text, legacy=True)
    for text in ["", "2", "0", "l", "z" * 22, "z" * 23, "2" * 40 + "3", "é", "a b", None, 5, b"22"]:
        yield f"decode {text!r}", lambda: shortuuid.decode(text), lambda: port.decode(text)
    for bad in ["", "a", "aaa"]:
        yield f"alphabet {bad!r}", lambda: shortuuid.ShortUUID(bad), lambda: port.ShortUUID(bad)
    yield "encode text", lambda: shortuuid.encode("x"), lambda: port.encode("x")
    for name in ["example.org", "https://example.org", "HTTP://x"]:
        yield f"uuid {name}", lambda: shortuuid.uuid(name), lambda: port.uuid(name)
    for a, b, name in pairs:
        yield f"get_alphabet {name!r}", a.get_alphabet, b.get_alphabet
        yield f"encoded_length {name!r}", lambda: a.encoded_length(20), lambda: b.encoded_length(20)
        yield f"random length {name!r}", lambda: len(a.random()), lambda: len(b.random())


def benches():
    rng = random.Random(2)
    ids = [uuid.UUID(int=rng.getrandbits(128)) for _ in range(500)]
    texts = [shortuuid.encode(u) for u in ids]
    yield "Encode 500 UUIDs", lambda: [shortuuid.encode(u) for u in ids], lambda: [port.encode(u) for u in ids]
    yield "Decode 500 texts", lambda: [shortuuid.decode(t) for t in texts], lambda: [port.decode(t) for t in texts]
    yield ("New UUID from a name", lambda: shortuuid.uuid("example.org"), lambda: port.uuid("example.org"))
