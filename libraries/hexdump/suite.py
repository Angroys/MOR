import contextlib
import io
import random

import hexdump
import mor_ffi

port = mor_ffi.load("hexdump")

LIBRARY = {
    "topic": "formats",
    "purpose": "Hex dumps with addresses and text, and back to bytes",
    "license": "Public Domain",
    "url": "https://pypi.org/project/hexdump/",
    "covers": "`hexdump` with its three kinds of result, `dumpgen`, `dump` with `size` and `sep`, `restore` for the formats of "
              "hexdump, Scapy and Far Manager, and `dehex`",
    "limits": "`dumpgen` and printing make the whole dump first, so an endless file does not work. A file that returns less "
              "than 16 bytes before its end, a negative `size` and data above 4 GB are refused. No command line tool and no "
              "`chunks` helpers.",
}


def printed(module, data):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        module.hexdump(data)
    return out.getvalue()


def scapy(data):
    return "\n".join(line[10:33] + line[34:] for line in hexdump.dumpgen(data))


def far(data):
    return "\n".join("0" + line[:33] + " \u2502 " + line[35:58] + "   " + line[60:].replace(".", "\u263a") for line in hexdump.dumpgen(data))


def damaged(rng, text):
    at = rng.randrange(len(text) + 1)
    return text[:at] + rng.choice(["", " ", ":", "\n", "G", "0", "\t", "\u00a0", "\u3000", "\u00e9", "  "]) + text[at + rng.randrange(3):]


def cases():
    rng = random.Random(1)
    inputs = [b"", b"\0", b"zzzz" * 12, b"o" * 17, b"p" * 24, b"q" * 26, b"line\nfeed\r\ntest", bytes(range(256)), rng.randbytes(70000)]
    inputs += [rng.randbytes(rng.randrange(1, 80)) for _ in range(120)]
    for data in inputs:
        name = f"{len(data)} bytes {data[:6]!r}"
        yield f"dump {name}", lambda: hexdump.hexdump(data, result="return"), lambda: port.hexdump(data, result="return")
        size, sep = rng.choice([1, 2, 2, 3, 4, 5, 8, 1000]), rng.choice([" ", "", ":", "\u2502", " - "])
        yield f"hex {name} {size} {sep!r}", lambda: hexdump.dump(data, size, sep), lambda: port.dump(data, size, sep)
        for text in (hexdump.hexdump(data, result="return"), scapy(data), far(data), data.hex()):
            yield f"restore {text[:60]!r}", lambda: hexdump.restore(text), lambda: port.restore(text)
            bad = damaged(rng, text)
            yield f"restore {bad[:90]!r}", lambda: hexdump.restore(bad), lambda: port.restore(bad)
    data = inputs[7]
    for kind in (bytearray, memoryview, io.BytesIO):
        yield (f"lines {kind.__name__}", lambda: list(hexdump.dumpgen(kind(data))), lambda: list(port.dumpgen(kind(data))))
    for value in (data, b"", io.BytesIO):
        make = (lambda: value(data)) if value is io.BytesIO else (lambda: value)
        yield "print", lambda: printed(hexdump, make()), lambda: printed(port, make())
        yield ("generator", lambda: list(hexdump.hexdump(make(), result="generator")),
               lambda: list(port.hexdump(make(), result="generator")))
    for bad in ("text", [1, 2], None, 5):
        yield f"dump {bad!r}", lambda: hexdump.hexdump(bad, result="return"), lambda: port.hexdump(bad, result="return")
        yield f"hex {bad!r}", lambda: hexdump.dump(bad), lambda: port.dump(bad)
    yield "other result", lambda: hexdump.hexdump(b"a", result="x"), lambda: port.hexdump(b"a", result="x")
    yield "size 0", lambda: hexdump.dump(b"a", 0), lambda: port.dump(b"a", 0)
    yield "restore bytes", lambda: hexdump.restore(b"00 11"), lambda: port.restore(b"00 11")
    for text in ("", " ", "00", "00 ", "000", "0011", "00 1", " 00\t11 \n22", "00\u00a011", "0 0", "zz", "\uff10\uff10"):
        yield f"dehex {text!r}", lambda: hexdump.dehex(text), lambda: port.dehex(text)
        yield f"restore {text!r}", lambda: hexdump.restore(text), lambda: port.restore(text)


def benches():
    rng = random.Random(2)
    data, packet = rng.randbytes(16384), rng.randbytes(60)
    text = hexdump.hexdump(data, result="return")
    yield ("Dump 16 KB", lambda: hexdump.hexdump(data, result="return"), lambda: port.hexdump(data, result="return"))
    yield ("Dump a packet of 60 bytes", lambda: hexdump.hexdump(packet, result="return"),
           lambda: port.hexdump(packet, result="return"))
    yield "Restore 16 KB from its dump", lambda: hexdump.restore(text), lambda: port.restore(text)
    yield "Hex text of 16 KB", lambda: hexdump.dump(data), lambda: port.dump(data)
