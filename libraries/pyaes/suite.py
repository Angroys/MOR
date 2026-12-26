import random

import mor_ffi
import pyaes

port = mor_ffi.load("pyaes")

LIBRARY = {
    "topic": "encoding",
    "purpose": "AES encryption without other packages",
    "license": "MIT",
    "url": "https://github.com/ricmoo/pyaes",
    "covers": "`AES`, `Counter` and the five modes of operation: ECB, CBC, CFB, OFB and CTR",
    "limits": "**Not audited and not constant-time: do not use it for real secrets.** `Encrypter`, `Decrypter`, the stream "
              "functions and the padding functions are missing. A counter with own changes is refused, and so is decryption in CFB mode with segments above 16 bytes, which "
              "fails in pyaes.",
}


def run(module, mode, args, calls):
    """Every result of a list of calls on one object, so that the state between calls counts too."""
    m = module.AESModesOfOperation[mode](*args)
    return [getattr(m, name)(data) for name, data in calls]


def ctr(module, key, start, sizes, data):
    c = module.Counter(start)
    m = module.AESModeOfOperationCTR(key, c)
    out = [m.encrypt(data[:n]) for n in sizes]
    c.increment()
    return out + [c.value]


def cases():
    rng = random.Random(1)
    for _ in range(150):
        key = rng.randbytes(rng.choice([16, 24, 32]))
        iv = rng.randbytes(16)
        mode = rng.choice(["ecb", "cbc", "cfb", "ofb"])
        args = {"ecb": (key,), "cbc": (key, rng.choice([iv, None])), "ofb": (key, rng.choice([iv, None])),
                "cfb": (key, iv, rng.choice([0, 1, 2, 8, 16, 20]))}[mode]
        unit = {"ecb": 16, "cbc": 16, "cfb": args[-1] or 1, "ofb": 1}[mode]
        calls = []
        for _ in range(rng.randrange(1, 6)):
            n = 16 if mode in ("ecb", "cbc") else unit * rng.randrange(0, 40)
            calls.append((rng.choice(["encrypt", "decrypt"]), rng.randbytes(n)))
        yield f"{mode} {len(key)} {args[2:]} {len(calls)}", lambda: run(pyaes, mode, args, calls), lambda: run(port, mode, args, calls)
    for start in [1, 0, 255, 2**128 - 1, 2**64 - 1, 2**130 + 5, -1] + [rng.getrandbits(128) for _ in range(20)]:
        key, sizes = rng.randbytes(16), [rng.randrange(50) for _ in range(5)]
        data = rng.randbytes(50)
        yield f"ctr {start} {sizes}", lambda: ctr(pyaes, key, start, sizes, data), lambda: ctr(port, key, start, sizes, data)
    for n in (16, 24, 32):
        key, block = rng.randbytes(n), list(rng.randbytes(16))
        yield f"AES {n}", lambda: pyaes.AES(key).encrypt(block), lambda: port.AES(key).encrypt(block)
        yield f"AES back {n}", lambda: pyaes.AES(key).decrypt(block), lambda: port.AES(key).decrypt(block)
    k = b"This_key_for_dem"
    odd = [("ecb", (b"short",), []), ("ecb", ("x" * 16,), []), ("ecb", (k,), [("encrypt", b"abc")]),
           ("cbc", (k, b"abc"), []), ("cbc", (k, "i" * 16), [("encrypt", "t" * 16)]), ("cbc", (k,), [("decrypt", b"")]),
           ("ecb", (k,), [("encrypt", "\xff" * 16)]), ("ecb", (k,), [("encrypt", "\u0100" * 16)]),
           ("cfb", (k, None), [("encrypt", b"abc")]), ("cfb", (k, None), [("encrypt", b"")]),
           ("cfb", (k, k, 8), [("encrypt", b"abc")]), ("cfb", (k, "i" * 16), [("encrypt", b"abc")]),
           ("cfb", (k, k), [("encrypt", "abc"), ("decrypt", "abc")]), ("ofb", (k, b"a"), []),
           ("ofb", (k, "i" * 16), [("encrypt", "abc"), ("encrypt", b"")]), ("ctr", (k,), [("encrypt", "abc")]),
           ("ecb", (bytearray(k),), [("encrypt", bytearray(k))])]
    for mode, args, calls in odd:
        yield f"{mode} {args} {calls}", lambda: run(pyaes, mode, args, calls), lambda: run(port, mode, args, calls)
    yield "AES with 15 values", lambda: pyaes.AES(k).encrypt([1] * 15), lambda: port.AES(k).encrypt([1] * 15)


def benches():
    rng = random.Random(2)
    key, iv, data = rng.randbytes(32), rng.randbytes(16), rng.randbytes(16_384)
    blocks = [data[i:i + 16] for i in range(0, 4096, 16)]
    short = b"16 bytes of text"

    def cbc(module):
        m = module.AESModeOfOperationCBC(key, iv)
        return b"".join([m.encrypt(b) for b in blocks])

    yield ("CTR mode, 16 KB with a 256-bit key", lambda: pyaes.AESModeOfOperationCTR(key).encrypt(data),
           lambda: port.AESModeOfOperationCTR(key).encrypt(data))
    yield "CBC mode, 4 KB, one call per block", lambda: cbc(pyaes), lambda: cbc(port)
    yield ("CFB mode, 16 bytes in segments of one byte", lambda: pyaes.AESModeOfOperationCFB(key, iv).encrypt(short),
           lambda: port.AESModeOfOperationCFB(key, iv).encrypt(short))
