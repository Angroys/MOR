import random

import mor_ffi
import pyDes

port = mor_ffi.load("pyDes")

LIBRARY = {
    "topic": "encoding",
    "purpose": "The old ciphers DES and Triple DES",
    "license": "MIT",
    "url": "https://pypi.org/project/pyDes/",
    "covers": "The classes `des` and `triple_des` in ECB and CBC mode, with both kinds of padding",
    "limits": "**Not audited and not constant-time: do not use it for real secrets.** DES itself is broken, so it is only for "
              "old data. The pad character must be one byte, and text must be ASCII.",
}


def run(module, kind, key, mode, iv, pad, padmode, calls):
    c = getattr(module, kind)(key, mode, iv, pad, padmode)
    return [getattr(c, name)(*args) for name, args in calls] + [c.getKey(), c.getIV(), c.getPadding(), c.key_size]


def cases():
    rng = random.Random(1)
    for _ in range(170):
        kind = rng.choice(["des", "triple_des"])
        key = rng.randbytes(8 if kind == "des" else rng.choice([16, 24]))
        mode = rng.choice([0, 1])
        iv = rng.choice([rng.randbytes(8), rng.randbytes(8), None])
        padmode = rng.choice([1, 2])
        pad = rng.choice([None, b"*", b"\0", " "]) if padmode == 1 else None
        data = rng.randbytes(rng.choice([0, 8, 16, 24, rng.randrange(30)]))
        try:
            text = getattr(pyDes, kind)(key, mode, iv, pad, padmode).encrypt(data)
        except ValueError:
            text = rng.randbytes(8)
        args = (kind, key, mode, iv, pad, padmode)
        label = f"{kind} {len(key)} {mode} {iv is not None} {pad!r} {padmode} {len(data)}"
        calls = [("encrypt", (data,))]
        yield f"encrypt {label}", lambda: run(pyDes, *args, calls), lambda: run(port, *args, calls)
        back = [("decrypt", (text,)), ("decrypt", (text, None, 2)), ("decrypt", (text, b"*", 1))]
        yield f"decrypt {label}", lambda: run(pyDes, *args, back), lambda: run(port, *args, back)
    k = b"DESCRYPT"
    odd = [
        ("des", b"short", 0, None, None, 1, []), ("des", "DESCRYPT", 0, None, None, 1, [("encrypt", ("textpads",))]),
        ("des", k, 1, b"abc", None, 1, []), ("des", k, 0, None, b"*", 2, []), ("des", k, 0, None, None, 1, [("encrypt", (b"abc",))]),
        ("des", k, 0, None, None, 1, [("encrypt", (b"abc", "*"))]), ("des", k, 0, None, None, 1, [("encrypt", (b"a", b"*", 2))]),
        ("des", k, 0, None, None, 1, [("decrypt", (b"abc",))]), ("des", k, 0, None, None, 1, [("encrypt", ("é" * 8,))]),
        ("des", k, 0, None, b"*", 1, [("crypt", (b"abc", 0))]), ("des", k, 0, None, None, 1, [("crypt", (b"abc", 0))]),
        ("des", k, 0, None, b"*", 1, [("crypt", (b"abc", 1))]), ("des", k, 0, None, None, 3, [("encrypt", (b"abc",))]),
        ("des", k, 1, None, None, 1, [("setIV", (k,)), ("encrypt", (k,)), ("setMode", (0,)), ("encrypt", (k,))]),
        ("des", k, 1, None, None, 1, [("setIV", (b"a",))]), ("triple_des", k, 0, None, None, 1, []),
        ("triple_des", k * 2, 0, None, None, 1, [("setPadding", (b"x",)), ("encrypt", (b"abc",)), ("setPadMode", (2,)), ("getPadMode", ())]),
        ("triple_des", k * 3, 1, None, None, 1, [("decrypt", (b"abc",))]), ("triple_des", k * 2, 1, None, None, 1, [("decrypt", (b"",))]),
        ("des", k, 0, None, None, 1, [("setKey", (b"12345678",)), ("encrypt", (k,))]),
    ]
    for args in odd:
        yield f"{args}", lambda: run(pyDes, *args), lambda: run(port, *args)


def benches():
    rng = random.Random(2)
    data = rng.randbytes(1024)
    a = pyDes.des(b"DESCRYPT", pyDes.CBC, b"\0" * 8, padmode=pyDes.PAD_PKCS5)
    b = port.des(b"DESCRYPT", port.CBC, b"\0" * 8, padmode=port.PAD_PKCS5)
    key = rng.randbytes(24)
    c, d = pyDes.triple_des(key), port.triple_des(key)
    small = b"8 bytes."
    yield "Encrypt 1 KB with DES in CBC mode", lambda: a.encrypt(data), lambda: b.encrypt(data)
    yield "Encrypt 8 bytes with Triple DES", lambda: c.encrypt(small), lambda: d.encrypt(small)
    yield "Set up a DES key", lambda: pyDes.des(small).getKey(), lambda: port.des(small).getKey()
