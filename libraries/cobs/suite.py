import array
import random

import mor_ffi
from cobs import cobs, cobsr

port = mor_ffi.load("cobs")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Byte stuffing for serial links (COBS and COBS/R)",
    "license": "MIT",
    "url": "https://github.com/cmcqueen/cobs-python",
    "covers": "`encode`, `decode`, `encoding_overhead` and `max_encoded_length` of `cobs` and `cobsr`",
    "limits": "The original runs in C as installed, and is compared that way.",
    "compiled": True,
}


def cases():
    rng = random.Random(1)
    inputs = [b"", b"\0", b"\0\0", b"a", b"\1", b"12345", b"\xff" * 3, b"12345\0" + b"6789"]
    for n in (252, 253, 254, 255, 256, 507, 508, 509, 762):
        for tail in (b"", b"\0", b"\xff", b"\xfe", b"\2"):
            inputs.append(b"\1" * n + tail)
    for _ in range(60):
        n = rng.choice([5, 30, 300, 1200])
        alphabet = rng.choice([b"\0\1", bytes(range(256)), b"\1\2\xff", b"\0" + b"abc" * 100])
        inputs.append(bytes(rng.choices(alphabet, k=rng.randrange(n))))
    for original, ours, name in ((cobs, port.cobs, "cobs"), (cobsr, port.cobsr, "cobsr")):
        for data in inputs:
            label = f"{len(data)} bytes {data[:6]!r} {data[-3:]!r}"
            yield f"{name} encode {label}", lambda: original.encode(data), lambda: ours.encode(data)
            text = original.encode(data)
            yield f"{name} decode {label}", lambda: original.decode(text), lambda: ours.decode(text)
            yield f"{name} decode raw {label}", lambda: original.decode(data), lambda: ours.decode(data)
            cut = text[:rng.randrange(len(text))]
            yield f"{name} decode cut {label}", lambda: original.decode(cut), lambda: ours.decode(cut)
        for other in (bytearray(b"a\0b"), memoryview(b"a\0b"), array.array("B", b"a\0b"), array.array("I", [1, 2]), "ab", 5):
            yield f"{name} encode {other!r}", lambda: original.encode(other), lambda: ours.encode(other)
        for n in (0, 1, 254, 255, 1000):
            yield f"{name} max {n}", lambda: original.max_encoded_length(n), lambda: ours.max_encoded_length(n)


def benches():
    rng = random.Random(2)
    packet = rng.randbytes(1000)
    text = cobs.encode(packet)
    large = bytes(rng.choices(b"\0\0\1\2\3", k=1_000_000))
    small = b"\1\0\2\3"
    yield "Encode a packet of 1,000 bytes", lambda: cobs.encode(packet), lambda: port.cobs.encode(packet)
    yield "Decode it", lambda: cobs.decode(text), lambda: port.cobs.decode(text)
    yield "Encode 1 MB with many zeros", lambda: cobs.encode(large), lambda: port.cobs.encode(large)
    yield "Encode 4 bytes", lambda: cobs.encode(small), lambda: port.cobs.encode(small)
