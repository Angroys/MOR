import random

import crcmod
import crcmod.predefined
import mor_ffi

port = mor_ffi.load("crcmod")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Checksums (CRC) with any polynomial of 8 to 64 bits",
    "license": "MIT",
    "url": "http://crcmod.sourceforge.net/",
    "covers": "`mkCrcFun`, `Crc`, `mkPredefinedCrcFun`, `PredefinedCrc` and all 41 predefined checks",
    "limits": "`generateCode` is missing. The original runs in C as installed, one byte at a time. The port reads eight "
              "bytes at a time, so its gain on long data comes from a better method.",
    "compiled": True,
}


def whole(module, args, parts):
    c = module.Crc(*args)
    for p in parts:
        c.update(p)
    d = c.copy()
    d.update(b"x")
    return [c.crcValue, c.digest(), c.hexdigest(), str(c), c.table, d.hexdigest(), c.new(b"abc").hexdigest(), c.digest_size]


def cases():
    rng = random.Random(1)
    names = [d["name"] for d in crcmod.predefined._crc_definitions]
    for name in names:
        a, b = crcmod.predefined.mkPredefinedCrcFun(name), port.mkPredefinedCrcFun(name)
        for n in (0, 9, rng.randrange(1, 40), rng.randrange(40, 2000)):
            data = b"123456789" if n == 9 else rng.randbytes(n)
            yield f"{name} {n} bytes", lambda: a(data), lambda: b(data)
        first = a(data[:7])
        yield f"{name} continued", lambda: a(data[7:], first), lambda: b(data[7:], first)
        yield (f"{name} class", lambda: crcmod.predefined.PredefinedCrc(name).new(data).hexdigest(),
               lambda: port.PredefinedCrc(name).new(data).hexdigest())
    for name in ["Crc32C", "CRC 32C", "crc32c", "nope", "", "32"]:
        yield (f"name {name!r}", lambda: crcmod.predefined.mkPredefinedCrcFun(name)(b"abc"),
               lambda: port.mkPredefinedCrcFun(name)(b"abc"))
    for _ in range(60):
        bits = rng.choice([8, 16, 24, 32, 64])
        args = (1 << bits | rng.getrandbits(bits), rng.choice([~0, 0, rng.getrandbits(bits)]), rng.random() < 0.5,
                rng.choice([0, ~0, rng.getrandbits(bits)]))
        parts = [rng.randbytes(rng.randrange(30)) for _ in range(3)]
        yield f"Crc {args}", lambda: whole(crcmod, args, parts), lambda: whole(port, args, parts)
    for poly in [0, 1, 0x7F, 0xFF, 0x1FF, 0x200, 1 << 40, 1 << 65, -5]:
        yield f"poly {poly}", lambda: crcmod.mkCrcFun(poly)(b"abc"), lambda: port.mkCrcFun(poly)(b"abc")
    a, b = crcmod.mkCrcFun(0x107), port.mkCrcFun(0x107)
    for data in [bytearray(b"abc"), memoryview(b"abc"), "abc", None, 5]:
        yield f"data {data!r}", lambda: a(data), lambda: b(data)


def benches():
    rng = random.Random(2)
    a, b = crcmod.predefined.mkPredefinedCrcFun("crc-32c"), port.mkPredefinedCrcFun("crc-32c")
    c, d = crcmod.predefined.mkPredefinedCrcFun("xmodem"), port.mkPredefinedCrcFun("xmodem")
    large, packet, small = rng.randbytes(1_000_000), rng.randbytes(1024), b"123456789"
    yield "CRC-32C of 1 MB", lambda: a(large), lambda: b(large)
    yield "XMODEM check of a 1 KB packet", lambda: c(packet), lambda: d(packet)
    yield "CRC-32C of 9 bytes", lambda: a(small), lambda: b(small)
    yield ("Make a new check function", lambda: crcmod.mkCrcFun(0x11021)(small), lambda: port.mkCrcFun(0x11021)(small))
