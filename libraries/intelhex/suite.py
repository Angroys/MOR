import io
import random

import intelhex
import mor_ffi

port = mor_ffi.load("intelhex")

LIBRARY = {
    "topic": "formats",
    "purpose": "Intel HEX files for microcontrollers",
    "license": "BSD-3-Clause",
    "url": "https://github.com/python-intelhex/intelhex",
    "covers": "`IntelHex`: loading HEX, binary data and dictionaries, `tobinstr`, `tobinarray`, `tobinfile`, `write_hex_file`, "
              "`todict`, `addresses`, `segments`, `minaddr` and `maxaddr`",
    "limits": "No access to single bytes with `ih[address]`, no `merge`, `puts`, `gets`, `dump` or `IntelHex16bit`, and none of "
              "the command line tools. Part of the gain is a better method: the port keeps blocks of memory, and the original "
              "a dictionary with one entry per byte. Error messages are shorter.",
}


def record(address, kind, data):
    body = bytes([len(data), address >> 8 & 255, address & 255, kind]) + bytes(data)
    return ":" + (body + bytes([-sum(body) & 255])).hex().upper()


def made(rng):
    lines, at = [], rng.randrange(0, 60000)
    for _ in range(rng.randrange(1, 14)):
        what = rng.random()
        if what < .68:
            data = rng.randbytes(rng.choice([1, 4, 16, 16, 32, 0]))
            lines.append(record(at & 0xFFFF, 0, data))
            at += len(data) + rng.choice([0, 0, 0, 0, 3, 100, -2])
        elif what < .78:
            lines.append(record(0, 4, [0, rng.choice([0, 1, 2, 8])]))
        elif what < .84:
            lines.append(record(0, 2, [rng.choice([0, 16]), 0]))
        elif what < .88:
            lines.append(record(0, rng.choice([3, 5]), rng.randbytes(4)))
        elif what < .92:
            lines.append(record(0, 1, []))
        elif what < .95:
            lines.append("")
        else:
            line = record(at & 0xFFFF, rng.randrange(0, 8), rng.randbytes(rng.randrange(0, 5)))
            lines.append(rng.choice([line, line[:-1], line[1:], line + "00", line.lower(), line.replace("0", "G", 1), " " + line,
                                     line[:-1] + "x"]))
    if rng.random() < .7:
        lines.append(record(0, 1, []))
    return rng.choice(["\n", "\n", "\r\n"]).join(lines) + rng.choice(["", "\n"])


def look(module, text, **options):
    ih = module.IntelHex(io.StringIO(text))
    out = io.StringIO()
    ih.write_hex_file(out, **options)
    return [out.getvalue(), ih.todict(), ih.addresses(), ih.minaddr(), ih.maxaddr(), len(ih), [tuple(s) for s in ih.segments()]]


def cases():
    rng = random.Random(9)
    fixed = ["", "\n", ":", ":00000001FF", ":00000001FF\njunk", "junk", ":00000001ff\r\r\n", record(0xFFFE, 0, b"abcd"),
             record(0, 5, [0] * 4), record(0, 5, [1] * 4) + "\n" + record(0, 3, [1] * 4), record(1, 4, [0, 0]), record(0, 4, [0]),
             record(0, 1, [1]), ":é", record(0, 4, [255, 255]) + "\n" + record(0xFFFF, 0, b"ab"),
             record(0, 0, b"ab") + "\n" + record(1, 0, b"c"), record(5, 0, b"ab") + "\n" + record(0, 0, b"cd")]
    for text in fixed + [made(rng) for _ in range(500)]:
        options = {"byte_count": rng.choice([16, 1, 7, 32, 255]), "eolstyle": rng.choice(["native", "CRLF"]),
                   "write_start_addr": rng.random() < .8}
        yield f"file {text[:80]!r} {options}", lambda: look(intelhex, text, **options), lambda: look(port, text, **options)
    good = record(20, 0, bytes(range(16))) + "\n" + record(50, 0, b"xyz") + "\n" + record(0, 1, [])
    for text in (good, ""):
        for _ in range(100):
            a, b = rng.choice([None, 0, 10, 25, 52, 80]), rng.choice([None, 0, 15, 30, 55, 90])
            size = rng.choice([None, None, None, 0, -1, 5, 40])

            def read(module):
                ih = module.IntelHex(io.StringIO(text))
                ih.padding = 7
                return [ih.tobinstr(a, b, size=size), ih.tobinarray(a, b, size=size).tolist()]
            yield f"read {bool(text)} {a} {b} {size}", lambda: read(intelhex), lambda: read(port)
    for _ in range(150):
        puts = [(rng.randbytes(rng.randrange(0, 12)), rng.randrange(0, 40)) for _ in range(rng.randrange(1, 6))]

        def put(module):
            ih = module.IntelHex({3: 1, 4: 2, 9: 3, "start_addr": {"EIP": 5}})
            for data, at in puts:
                ih.frombytes(data, offset=at)
            ih.loadbin(io.BytesIO(b"end"), offset=33)
            copy = module.IntelHex(ih)
            return [copy.todict(), copy.tobinstr()]
        yield f"put {puts}", lambda: put(intelhex), lambda: put(port)
    for bad in ({-1: 2}, {"a": 1}, {1: 256}, {1: "x"}, 5):
        yield (f"source {bad!r}", lambda: look_source(intelhex, bad), lambda: look_source(port, bad))
    for options in ({"byte_count": 0}, {"byte_count": 256}, {"eolstyle": "LF"}):
        yield f"options {options}", lambda: look(intelhex, good, **options), lambda: look(port, good, **options)


def look_source(module, source):
    ih = module.IntelHex(source)
    out = io.StringIO()
    ih.write_hex_file(out)
    return out.getvalue()


def benches():
    data = random.Random(10).randbytes(65536)
    ih = intelhex.IntelHex()
    ih.frombytes(data, 0x8000)
    out = io.StringIO()
    ih.write_hex_file(out)
    text = out.getvalue()
    small = "\n".join(text.split("\n")[:3]) + "\n:00000001FF\n"

    def convert(module, source):
        return module.IntelHex(io.StringIO(source)).tobinstr()

    def write(module):
        x = module.IntelHex()
        x.frombytes(data, 0x8000)
        f = io.StringIO()
        x.write_hex_file(f)
        return f.getvalue()
    yield "Turn a HEX file of 64 KB into bytes", lambda: convert(intelhex, text), lambda: convert(port, text)
    yield "Write 64 KB as a HEX file", lambda: write(intelhex), lambda: write(port)
    yield "Read a file with two records", lambda: convert(intelhex, small), lambda: convert(port, small)
