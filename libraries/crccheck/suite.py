import random

import crccheck.checksum
import crccheck.crc
import mor_ffi

port = mor_ffi.load("crccheck")

LIBRARY = {
    "topic": "encoding",
    "purpose": "CRCs of any kind, by name or by parameters, and simple checksums",
    "license": "MIT",
    "url": "https://github.com/MartinScharrer/crccheck",
    "covers": "All CRC classes with their other names, `Crc` with parameters of your own, the sum and XOR checksum classes, `find` and "
              "`identify`",
    "limits": "CRCs of up to 128 bits and checksums of up to 64 bits, with a polynomial and a first value that fit in the width. "
              "All classes are in one module, and there is no command line. "
              "For 64 bytes and more the port uses a table of 256 entries, while the original goes bit by bit, so part of the gain "
              "comes from the better algorithm.",
}

crc, sums = crccheck.crc, crccheck.checksum


def everything(cls, data, order):
    """The results in all forms, and those of the data in two parts."""
    x = cls().process(data[:7])
    middle = x.value()
    y = x.copy()
    x.process(data[7:])
    return [cls.calc(data), cls.calchex(data, None, order), cls.calcbytes(data, byteorder=order), middle, x.final(), x.value(),
            x.finalhex(order), y.final(), x.reset().final(), cls.width(), cls.bytewidth()]


def config(cls):
    return [cls.__name__, cls.width(), cls.poly(), cls.initvalue(), cls.reflect_input(), cls.reflect_output(), cls.xor_output(),
            cls.check_result(), cls.residue()]


def cases():
    rng = random.Random(1)
    names = [n for n, c in vars(crc).items() if isinstance(c, type) and issubclass(c, crc.CrcBase) and n not in ("Crc", "CrcBase")]
    for name in names:
        a, b = getattr(crc, name), getattr(port, name)
        yield f"parameters {name}", lambda: config(a), lambda: config(b)
        yield f"selftest {name}", a.selftest, b.selftest
        for size in (rng.randrange(0, 20), rng.randrange(20, 400)):
            data, order = rng.randbytes(size), rng.choice(["big", "little"])
            yield f"{name} {size} bytes", lambda: everything(a, data, order), lambda: everything(b, data, order)
        first = rng.getrandbits(a.width())
        yield f"{name} from {first}", lambda: a.calc(b"some data", first), lambda: b.calc(b"some data", first)
    for _ in range(150):
        width = rng.choice([1, 2, 7, 8, 9, 16, 31, 33, 63, 64, 65, 72, 82, 100, 127, 128, rng.randrange(1, 129)])
        args = (width, rng.getrandbits(width), rng.getrandbits(width), rng.random() < 0.5, rng.random() < 0.5, rng.getrandbits(width))
        data = rng.randbytes(rng.choice([0, 1, 5, 63, 64, 65, 200]))
        yield (f"Crc{args}"[:70], lambda: [crc.Crc(*args).calc(data), crc.Crc(*args).calchex(data), crc.Crc(*args).process(data).value()],
               lambda: [port.Crc(*args).calc(data), port.Crc(*args).calchex(data), port.Crc(*args).process(data).value()])
    for name in ("Checksum8", "Checksum16", "Checksum32", "ChecksumXor8", "ChecksumXor16", "ChecksumXor32"):
        a, b = getattr(sums, name), getattr(port, name)
        for order in ("big", "little"):
            yield f"selftest {name}", lambda: a.selftest(byteorder=order), lambda: b.selftest(byteorder=order)
            for size in (0, 1, 3, 9, 200):
                data = rng.randbytes(size)
                yield f"{name} {order} {size}", lambda: everything(a, data, order), lambda: everything(b, data, order)
                yield f"{name} read {order} {size}", lambda: a.calc(data, byteorder=order), lambda: b.calc(data, byteorder=order)
    for _ in range(60):
        name, width = rng.choice(["Checksum", "ChecksumXor"]), rng.choice([8, 24, 40, 56, 64, 12, 0])
        first, order, data = rng.getrandbits(width), rng.choice(["big", "little"]), rng.randbytes(rng.randrange(70))
        yield (f"{name}({width}) {len(data)}", lambda: getattr(sums, name)(width, first, order).process(data).final(),
               lambda: getattr(port, name)(width, first, order).process(data).final())
    for data in [[1, 2, 255], (0,), bytearray(b"abc"), memoryview(b"abc"), "abc", 5, None, [1.5], ["a"]]:
        yield f"data {data!r}", lambda: crc.Crc32.calc(data), lambda: port.Crc32.calc(data)
    yield "first value too large", lambda: crc.Crc8.calc(b"a", 256), lambda: port.Crc8.calc(b"a", 256)
    yield "no width", lambda: crc.Crc(0, 1).calc(b"a"), lambda: port.Crc(0, 1).calc(b"a")
    for wanted in [{"width": 16}, {"width": 32, "initvalue": 0xFFFFFFFF}, {"poly": 0x1021, "reflect_input": True}, {"residue": 0}, {}]:
        yield f"find {wanted}", lambda: [c.__name__ for c in crc.find(**wanted)], lambda: [c.__name__ for c in port.find(**wanted)]
    for _ in range(12):
        data = rng.randbytes(rng.randrange(1, 30))
        value, width = rng.choice(crc.ALLCRCCLASSES).calc(data), rng.choice([None, 16, 32])
        yield (f"identify {value}", lambda: [c.__name__ for c in crc.identify(data, value, width, one=False)],
               lambda: [c.__name__ for c in port.identify(data, value, width, one=False)])
        yield (f"identify one {value}", lambda: getattr(crc.identify(data, value, width), "__name__", None),
               lambda: getattr(port.identify(data, value, width), "__name__", None))


def benches():
    rng = random.Random(2)
    messages = [rng.randbytes(20) for _ in range(100)]
    large = rng.randbytes(10_000)
    frame = rng.randbytes(16)
    value = crc.Crc64Xz.calc(frame)
    yield ("Crc16Modbus of 100 messages of 20 bytes", lambda: [crc.Crc16Modbus.calc(m) for m in messages],
           lambda: [port.Crc16Modbus.calc(m) for m in messages])
    yield "Crc32 of 10 KB", lambda: crc.Crc32.calc(large), lambda: port.Crc32.calc(large)
    yield ("Find which CRC fits a message of 16 bytes", lambda: crc.identify(frame, value).__name__,
           lambda: port.identify(frame, value).__name__)
    yield "Checksum32 of 10 KB", lambda: sums.Checksum32.calc(large), lambda: port.Checksum32.calc(large)
