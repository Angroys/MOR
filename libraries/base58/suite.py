import random

import base58
import mor_ffi

port = mor_ffi.load("base58")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Base58 text, as in Bitcoin addresses",
    "license": "MIT",
    "url": "https://github.com/keis/base58",
    "covers": "`b58encode` and `b58decode` with the Bitcoin alphabet",
    "limits": "No other alphabets, no checksum functions and no `autofix`.",
}


def cases():
    rng = random.Random(1)
    inputs = [b"", b"\0", b"\0\0\0", b"hello world", bytes(range(256))]
    inputs += [rng.randbytes(rng.randrange(1, 90)) for _ in range(150)]
    for data in inputs:
        yield f"encode {data[:12]!r}", lambda: base58.b58encode(data), lambda: port.b58encode(data)
        text = base58.b58encode(data)
        yield f"decode {text[:12]!r}", lambda: base58.b58decode(text), lambda: port.b58decode(text)
    for bad in ["0", "abcI", "l", "a b", "abc ", "\t2", "é"]:
        yield f"decode {bad!r}", lambda: base58.b58decode(bad), lambda: port.b58decode(bad)


def benches():
    rng = random.Random(2)
    keys = [rng.randbytes(32) for _ in range(500)]
    texts = [base58.b58encode(k) for k in keys]
    large = rng.randbytes(4096)
    yield ("Encode 500 keys of 32 bytes", lambda: [base58.b58encode(k) for k in keys],
           lambda: [port.b58encode(k) for k in keys])
    yield ("Decode 500 keys of 32 bytes", lambda: [base58.b58decode(t) for t in texts],
           lambda: [port.b58decode(t) for t in texts])
    yield "Encode 4 KB at once", lambda: base58.b58encode(large), lambda: port.b58encode(large)
