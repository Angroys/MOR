import random

import mor_ffi
import pyscrypt

port = mor_ffi.load("pyscrypt")

LIBRARY = {
    "topic": "encoding",
    "purpose": "The scrypt function, which turns a password into a key",
    "license": "MIT",
    "url": "https://github.com/ricmoo/pyscrypt",
    "covers": "`hash`",
    "limits": "**Not audited and not constant-time: do not use it for real secrets.** The encrypted file format "
              "(`ScryptFile`) and `aesctr` are missing. At most 2 GB of memory. Python's own `hashlib.scrypt` does the same "
              "and runs in C.",
}


def cases():
    rng = random.Random(1)
    vectors = [(b"", b"", 16, 1, 1, 64), (b"password", b"NaCl", 32, 2, 2, 64), (b"\0" * 70, b"\xff" * 100, 4, 1, 1, 5),
               (b"a", b"b", 2, 1, 0, 40), (b"a", b"b", 2, 0, 0, 40), (b"a", b"b", 2, 1, 1, 0), (b"a", b"b", 2, 1, 1, -1)]
    for _ in range(100):
        vectors.append((rng.randbytes(rng.randrange(80)), rng.randbytes(rng.randrange(70)), 2 ** rng.randrange(1, 6),
                        rng.randrange(1, 4), rng.randrange(1, 4), rng.randrange(1, 100)))
    vectors += [(b"a", b"b", 3, 1, 1, 8), (b"a", b"b", 1, 1, 1, 8), (b"a", b"b", 0, 1, 1, 8), (b"a", b"b", -2, 1, 1, 8),
                ("a", b"b", 2, 1, 1, 8), (b"a", "b", 2, 1, 1, 8), (b"a", b"b", 2, 0, 1, 8), (b"a", b"b", 2.0, 1, 1, 8)]
    for v in vectors:
        yield f"{v[0][:8]!r} {v[1][:8]!r} {v[2:]}", lambda: pyscrypt.hash(*v), lambda: port.hash(*v)


def benches():
    yield ("One key with N=128, r=8", lambda: pyscrypt.hash(b"password", b"NaCl", 128, 8, 1, 64),
           lambda: port.hash(b"password", b"NaCl", 128, 8, 1, 64))
    yield ("Smallest settings, N=2, r=1", lambda: pyscrypt.hash(b"password", b"NaCl", 2, 1, 1, 32),
           lambda: port.hash(b"password", b"NaCl", 2, 1, 1, 32))
