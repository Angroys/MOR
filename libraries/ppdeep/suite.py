import random
import tempfile

import mor_ffi
import ppdeep

port = mor_ffi.load("ppdeep")

LIBRARY = {
    "topic": "encoding",
    "purpose": "Fuzzy hashes that show how alike two files are, compatible with ssdeep",
    "license": "Apache-2.0",
    "url": "https://github.com/elceef/ppdeep",
    "covers": "`hash`, `hash_from_file` and `compare`, which is the whole library",
    "limits": "`hash_from_file` reads the whole file into memory. `compare` finds common parts with a better method.",
}


def cases():
    rng = random.Random(1)
    words = [rng.randbytes(rng.randrange(2, 9)) for _ in range(200)]
    texts = [b"", b"\0", b"\0" * 5000, b"a", b"a" * 1000, bytes(range(256)) * 10, "héllo", "abc" * 100]
    for _ in range(70):
        n = rng.choice([10, 100, 200, 1000, 5000, 20000])
        data = rng.randbytes(rng.randrange(1, n)) if rng.random() < 0.5 else b"".join(rng.choices(words, k=n // 6))
        texts.append(data)
        edited = bytearray(data)
        for _ in range(rng.randrange(1, 6)):
            edited[rng.randrange(len(edited))] = rng.randrange(256)
        texts.append(bytes(edited) + rng.randbytes(rng.choice([0, 0, 10, len(data)])))
    hashes = []
    for data in texts:
        yield f"hash {len(data)} {data[:8]!r}", lambda: ppdeep.hash(data), lambda: port.hash(data)
        hashes.append(ppdeep.hash(data))
    pairs = list(zip(hashes, hashes[1:])) + [(rng.choice(hashes), rng.choice(hashes)) for _ in range(80)]
    pairs += [("3:abcdefgh:x", "3:abcdefgx:x"), ("6:abcdefgh:abcdefgh", "3:abcdefgx:abcdefghi"), ("3::", "3::"),
              ("0:abcdefgh:a", "0:abcdefgi:a"), ("3:aaaaaaaaaa:b", "3:aaa:b"), ("3:a", "3:a:b"), ("x:a:b", "3:a:b"),
              ("3:a:b:c", "3:a:b"), (" 3 :abcdefgh:", "3:abcdefgx:"), ("", ""), (None, "3::"), (b"3::", "3::"),
              ("1_2:abcdefgh:", "12:abcdefghi:"), ("-3:abcdefgh:", "-3:abcdefghi:")]
    for a, b in pairs:
        yield f"compare {a} {b}", lambda: ppdeep.compare(a, b), lambda: port.compare(a, b)
    with tempfile.NamedTemporaryFile() as f:
        f.write(texts[-1])
        f.flush()
        yield "file", lambda: ppdeep.hash_from_file(f.name), lambda: port.hash_from_file(f.name)
    yield "no file", lambda: ppdeep.hash_from_file("/nowhere/x"), lambda: port.hash_from_file("/nowhere/x")
    yield "hash of a number", lambda: ppdeep.hash(5), lambda: port.hash(5)


def benches():
    rng = random.Random(2)
    data = rng.randbytes(50_000)
    a = ppdeep.hash(data)
    b = ppdeep.hash(data[:20_000] + b"changed" + data[20_000:])
    small = data[:100]
    yield "Hash 50 KB", lambda: ppdeep.hash(data), lambda: port.hash(data)
    yield "Compare two hashes", lambda: ppdeep.compare(a, b), lambda: port.compare(a, b)
    yield "Hash 100 bytes", lambda: ppdeep.hash(small), lambda: port.hash(small)
