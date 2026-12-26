import json
import random

import mor_ffi
from lzstring import LZString

port = mor_ffi.load("lzstring").LZString

LIBRARY = {
    "topic": "encoding",
    "purpose": "Compression of text into text, such as for links and browser storage",
    "license": "MIT",
    "url": "https://github.com/gkovacs/lz-string-python",
    "covers": "All functions of the class `LZString`",
    "limits": "`decompressFromUTF16` always fails, as it does in lzstring 1.0.4, because of a mistake there.",
}

PAIRS = [("compress", "decompress"), ("compressToBase64", "decompressFromBase64"),
         ("compressToEncodedURIComponent", "decompressFromEncodedURIComponent"),
         ("compressToUTF16", "decompressFromUTF16")]


def cases():
    rng = random.Random(1)
    texts = ["", "a", "aaaaaaaaaaaaaaaaaaaaaaaaaaaa", "hello world", "日本語テキスト日本語", "\U0001f600 smile \U0001f600", "\0\0",
             "\ud800\udc00", "\xff\u0100", "".join(map(chr, range(400))), "".join(map(chr, range(400))) * 2]
    for _ in range(45):
        letters = rng.choice(["ab", "abcdefgh ", "aé日\U0001f600", "0123456789{}\":,"])
        texts.append("".join(rng.choices(letters, k=rng.randrange(1, rng.choice([10, 100, 1500])))))
    for text in texts:
        for pack, unpack in PAIRS:
            f, g = getattr(LZString, pack), getattr(port, pack)
            yield f"{pack} {len(text)} {text[:10]!r}", lambda: f(text), lambda: g(text)
            packed = f(text)
            f2, g2 = getattr(LZString, unpack), getattr(port, unpack)
            yield f"{unpack} {len(text)} {text[:10]!r}", lambda: f2(packed), lambda: g2(packed)
            broken = list(packed)
            broken[rng.randrange(len(broken))] = rng.choice("AZaz09+/=- é")
            broken = "".join(broken)
            yield f"{unpack} broken {broken[:20]!r}", lambda: f2(broken), lambda: g2(broken)
            cut = packed[:rng.randrange(len(packed) + 1)]
            yield f"{unpack} cut {cut[:20]!r}", lambda: f2(cut), lambda: g2(cut)
    for pack, unpack in PAIRS:
        for name in (pack, unpack):
            yield f"{name} None", lambda: getattr(LZString, name)(None), lambda: getattr(port, name)(None)
            yield f"{name} empty", lambda: getattr(LZString, name)(""), lambda: getattr(port, name)("")
    for _ in range(200):
        junk = "".join(rng.choices("ABCDQghwxyz019+/=", k=rng.randrange(1, 12)))
        yield f"junk {junk}", lambda: LZString.decompressFromBase64(junk), lambda: port.decompressFromBase64(junk)


def benches():
    rng = random.Random(2)
    text = json.dumps([{"id": i, "name": rng.choice(["Ann", "Bob", "Cy"]), "value": rng.randrange(1000)} for i in range(200)])
    packed = LZString.compressToBase64(text)
    small = "hello world"
    yield (f"Compress {len(text) / 1000:.0f} KB of JSON to Base64", lambda: LZString.compressToBase64(text),
           lambda: port.compressToBase64(text))
    yield "Read it back", lambda: LZString.decompressFromBase64(packed), lambda: port.decompressFromBase64(packed)
    yield "Compress 11 characters", lambda: LZString.compress(small), lambda: port.compress(small)
