import random
import uuid

import mor_ffi
import ulid
from ulid import base32

port = mor_ffi.load("python-ulid")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Sortable unique identifiers (ULID)",
    "license": "MIT",
    "url": "https://github.com/mdomke/python-ulid",
    "covers": "`encode` and `decode` of `ulid.base32`, and a `ULID` class that reads, writes and compares existing values",
    "limits": "It does not make new ULIDs, so there is no clock, randomness or monotonic policy. No Pydantic support, and a "
              "`ULID` can be compared only with another `ULID`.",
}


def fields(module, text):
    u = module.ULID.from_str(text)
    return [str(u), repr(u), u.hex, u.milliseconds, u.timestamp, int(u), u.bytes, u.to_uuid()]


def cases():
    rng = random.Random(1)
    ids = [bytes(16), b"\xff" * 16, bytes(range(16))] + [rng.randbytes(16) for _ in range(100)]
    for i in ids:
        yield f"encode {i.hex()}", lambda: base32.encode(i), lambda: port.encode(i)
        text = base32.encode(i)
        mixed = "".join(rng.choice([c, c.lower()]) for c in text)
        for t in (text, mixed):
            yield f"decode {t}", lambda: base32.decode(t), lambda: port.decode(t)
        yield f"fields {text}", lambda: fields(ulid, text), lambda: fields(port, text)
        other = rng.choice(ids)
        yield (f"order {text}", lambda: ulid.ULID(i) < ulid.ULID(other), lambda: port.ULID(i) < port.ULID(other))
        yield (f"uuid {text}", lambda: str(ulid.ULID.from_uuid(uuid.UUID(bytes=i))),
               lambda: str(port.ULID.from_uuid(uuid.UUID(bytes=i))))
    good = "01ARZ3NDEKTSV4RRFFQ69G5FAV"
    for bad in ["", good[:-1], good + "0", "8" + good[1:], "z" + good[1:], good[:-1] + "U", good[:-1] + "i",
                good[:-1] + "é", good[:-1] + " ", good[:-1] + "\ud800"]:
        yield f"decode {bad!r}", lambda: base32.decode(bad), lambda: port.decode(bad)
        yield f"from_str {bad!r}", lambda: str(ulid.ULID.from_str(bad)), lambda: str(port.ULID.from_str(bad))
    for bad in [b"", b"\0" * 15, b"\0" * 17]:
        yield f"encode {bad!r}", lambda: base32.encode(bad), lambda: port.encode(bad)
        yield f"ULID {bad!r}", lambda: str(ulid.ULID(bad)), lambda: str(port.ULID(bad))
    yield "ULID of text", lambda: ulid.ULID("x"), lambda: port.ULID("x")
    yield "from_str of bytes", lambda: ulid.ULID.from_str(b"x"), lambda: port.ULID.from_str(b"x")


def benches():
    rng = random.Random(2)
    ids = [rng.randbytes(16) for _ in range(500)]
    texts = [base32.encode(i) for i in ids]
    yield ("Read 500 ULIDs", lambda: [ulid.ULID.from_str(t).bytes for t in texts],
           lambda: [port.ULID.from_str(t).bytes for t in texts])
    yield ("Write 500 ULIDs", lambda: [str(ulid.ULID(i)) for i in ids], lambda: [str(port.ULID(i)) for i in ids])
    yield ("Encode one", lambda: base32.encode(ids[0]), lambda: port.encode(ids[0]))
