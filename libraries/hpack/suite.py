import random

import hpack
import mor_ffi
from hpack.huffman import HuffmanEncoder
from hpack.huffman_constants import REQUEST_CODES, REQUEST_CODES_LENGTH
from hpack.huffman_table import decode_huffman

port = mor_ffi.load("hpack")
coder = HuffmanEncoder(REQUEST_CODES, REQUEST_CODES_LENGTH)

LIBRARY = {
    "topic": "encoding",
    "purpose": "Compression of HTTP/2 headers",
    "license": "MIT",
    "url": "https://github.com/python-hyper/hpack",
    "covers": "`Encoder`, `Decoder` with their size limits, `HeaderTuple`, `NeverIndexedHeaderTuple`, `decode_huffman`, and "
              "`huffman_encode` for the encoder of the Huffman code",
    "limits": "After an error a `Decoder` refuses further blocks, because HTTP/2 closes the connection there. The table "
              "cannot be read or changed directly, and `Encoder.add` is missing. Tables up to 1 GB.",
}

NAMES = [":method", ":path", ":status", ":authority", "accept", "cookie", "x-custom", "user-agent", "é", "", "content-length"]
VALUES = ["GET", "/", "200", "404", "", "gzip, deflate", "a=b; c=d", "long " * 30, "日本", "42", "\n\0\x7f"]


def some_headers(rng):
    return [(rng.choice(NAMES), rng.choice(VALUES + [str(rng.randrange(10**6))])) for _ in range(rng.randrange(0, 12))]


def encode_all(module, blocks, sizes, huffman):
    e = module.Encoder()
    out = []
    for headers, size in zip(blocks, sizes):
        for s in size:
            e.header_table_size = s
        out.append(e.encode(headers, huffman))
    return out + [e.header_table_size]


def decode_all(module, blocks, raw=False, allowed=4096, **options):
    d = module.Decoder(**options)
    d.max_allowed_table_size = allowed
    out = []
    for b in blocks:
        out.append([[list(h), h.indexable] for h in d.decode(b, raw)])
    return out + [d.header_table_size]


def kind(f):
    """The name of the error too, because HTTP/2 programs tell these apart."""
    try:
        return f()
    except hpack.HPACKError as e:
        return type(e).__name__
    except port.HPACKError as e:
        return type(e).__name__


def cases():
    rng = random.Random(1)
    for i in range(100):
        blocks = [some_headers(rng) for _ in range(rng.randrange(1, 8))]
        if i % 5 == 0:
            blocks = [[h + (rng.choice([True, False, None]),) for h in b] for b in blocks]
        elif i % 5 == 1:
            blocks = [dict(b) for b in blocks]
        elif i % 5 == 2:
            blocks = [[(k.encode(), v.encode()) for k, v in b] for b in blocks]
        sizes = [rng.choice([[], [], [], [0], [100], [4096], [0, 4096], [200, 200], [5000, 60]]) for _ in blocks]
        huffman = rng.random() < 0.7
        yield f"encode {i}", lambda: encode_all(hpack, blocks, sizes, huffman), lambda: encode_all(port, blocks, sizes, huffman)
        packed = encode_all(hpack, blocks, sizes, huffman)[:-1]
        for raw in (False, True):
            for allowed in (4096, 5000):
                yield (f"decode {i} {raw} {allowed}", lambda: kind(lambda: decode_all(hpack, packed, raw, allowed)),
                       lambda: kind(lambda: decode_all(port, packed, raw, allowed)))
        whole = b"".join(packed)
        for _ in range(4):
            broken = bytearray(whole or b"\0")
            for _ in range(rng.randrange(1, 4)):
                broken[rng.randrange(len(broken))] = rng.randrange(256)
            broken = bytes(broken[:rng.randrange(1, len(broken) + 1)])
            yield (f"decode broken {broken[:20].hex()}", lambda: kind(lambda: decode_all(hpack, [broken], True)),
                   lambda: kind(lambda: decode_all(port, [broken], True)))
    for _ in range(150):
        data = rng.randbytes(rng.randrange(1, 12))
        yield (f"decode junk {data.hex()}", lambda: kind(lambda: decode_all(hpack, [data])),
               lambda: kind(lambda: decode_all(port, [data])))
        yield f"huffman junk {data.hex()}", lambda: kind(lambda: decode_huffman(data)), lambda: kind(lambda: port.decode_huffman(data))
        yield f"huffman {data.hex()}", lambda: coder.encode(data), lambda: port.huffman_encode(data)
        packed = coder.encode(data)
        yield f"huffman back {data.hex()}", lambda: decode_huffman(packed), lambda: port.decode_huffman(packed)
    for name in ("", b"", None):
        yield f"huffman {name!r}", lambda: coder.encode(name), lambda: port.huffman_encode(name)
    large = hpack.Encoder().encode([("a", "b" * 500)] * 20)
    for limit in (0, 500, 533, 534, 10000):
        yield (f"list limit {limit}", lambda: kind(lambda: decode_all(hpack, [large], max_header_list_size=limit)),
               lambda: kind(lambda: decode_all(port, [large], max_header_list_size=limit)))
    for module_headers in ("HeaderTuple", "NeverIndexedHeaderTuple"):
        yield (module_headers, lambda: hpack.Encoder().encode([getattr(hpack, module_headers)("a", "b")]),
               lambda: port.Encoder().encode([getattr(port, module_headers)("a", "b")]))
    yield "numbers", lambda: hpack.Encoder().encode([("a", 5)]), lambda: port.Encoder().encode([("a", 5)])


def benches():
    request = [(":method", "GET"), (":scheme", "https"), (":authority", "www.example.com"), (":path", "/articles?page=2"),
               ("accept", "text/html,application/xhtml+xml"), ("accept-encoding", "gzip, deflate, br"),
               ("accept-language", "en-US,en;q=0.9"), ("user-agent", "Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101"),
               ("cookie", "session=5f2b8c1e9d; theme=dark"), ("cache-control", "max-age=0")]
    packed = hpack.Encoder().encode(request)
    a, b = hpack.Encoder(), port.Encoder()
    a.encode(request)
    b.encode(request)
    yield "Encode the first request, 10 headers", lambda: hpack.Encoder().encode(request), lambda: port.Encoder().encode(request)
    yield ("Decode it", lambda: [tuple(h) for h in hpack.Decoder().decode(packed)],
           lambda: [tuple(h) for h in port.Decoder().decode(packed)])
    yield "Encode the same request again", lambda: a.encode(request), lambda: b.encode(request)
