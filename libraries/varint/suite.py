import random

import mor_ffi
import varint

port = mor_ffi.load("varint")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Whole numbers in as few bytes as needed, as in Protocol Buffers",
    "license": "MIT",
    "url": "https://github.com/fmoo/python-varint",
    "covers": "`encode` and `decode_bytes`, with numbers of any size",
    "limits": "No `decode_stream`. A negative number raises a ValueError, while the original never returns.",
}


def cases():
    rng = random.Random(1)
    numbers = [0, 1, 127, 128, 150, 300, 16383, 16384, 2**32, 2**56 - 1, 2**56, 2**63 - 1, 2**63, 2**64 - 1, 2**64, 2**70 - 1,
               2**70, 10**300, True, False]
    numbers += [rng.getrandbits(rng.randrange(1, 70)) for _ in range(120)]
    numbers += [rng.getrandbits(rng.randrange(70, 2000)) for _ in range(40)]
    for n in numbers:
        yield f"encode {n}"[:60], lambda: varint.encode(n), lambda: port.encode(n)
        data = varint.encode(n) + rng.randbytes(rng.randrange(3))
        yield f"decode {data[:12]!r}", lambda: varint.decode_bytes(data), lambda: port.decode_bytes(data)
    for _ in range(150):
        data = bytes(rng.choice([0, 1, 127, 128, 255, rng.randrange(256)]) for _ in range(rng.randrange(0, 14)))
        yield f"decode {data!r}", lambda: varint.decode_bytes(data), lambda: port.decode_bytes(data)
    for bad in ["1", None, 1.5, b"1"]:
        yield f"encode {bad!r}", lambda: varint.encode(bad), lambda: port.encode(bad)
    for data in ["abc", b"\x80" * 30, b"\x80" * 30 + b"\0", bytearray(b"\x96\x01"), memoryview(b"\x05"), None, 7]:
        yield f"decode {data!r}"[:60], lambda: varint.decode_bytes(data), lambda: port.decode_bytes(data)


def benches():
    rng = random.Random(2)
    small = [rng.getrandbits(rng.choice([7, 14, 21, 28])) for _ in range(500)]
    large = [rng.getrandbits(64) for _ in range(500)]
    small_bytes, large_bytes = [varint.encode(n) for n in small], [varint.encode(n) for n in large]
    yield ("Encode 500 numbers of up to 28 bits", lambda: [varint.encode(n) for n in small],
           lambda: [port.encode(n) for n in small])
    yield ("Decode 500 numbers of up to 28 bits", lambda: [varint.decode_bytes(b) for b in small_bytes],
           lambda: [port.decode_bytes(b) for b in small_bytes])
    yield ("Encode 500 numbers of 64 bits", lambda: [varint.encode(n) for n in large],
           lambda: [port.encode(n) for n in large])
    yield ("Decode 500 numbers of 64 bits", lambda: [varint.decode_bytes(b) for b in large_bytes],
           lambda: [port.decode_bytes(b) for b in large_bytes])
