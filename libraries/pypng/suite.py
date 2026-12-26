import array
import copy
import io
import random
import struct
import warnings
import zlib

import png

import mor_ffi

port = mor_ffi.load("pypng")
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "graphics",
    "purpose": "Read PNG files without Pillow",
    "license": "MIT",
    "url": "https://gitlab.com/drj11/pypng",
    "covers": "`Reader` with `read`, `read_flat`, `preamble`, `chunk`, `chunks` and `palette`, for all colour types, "
              "depths and interlaced images",
    "limits": "Reading only: no `Writer`, `from_array` or conversions such as `asRGBA8`. Python's own zlib unpacks the "
              "data in both versions. `read` decodes the whole image at once, so an error shows up there and not while "
              "you walk through the rows. An interlaced file that is cut off in its last pass is refused.",
}
PASSES = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
PLANES = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def chunk(kind, data):
    return struct.pack("!I", len(data)) + kind + data + struct.pack("!I", zlib.crc32(kind + data))


def scanlines(rng, w, h, depth, planes, interlace):
    """Random filters and bytes. Every byte is valid, because the decoder adds them up again."""
    out = bytearray()
    for x0, y0, dx, dy in PASSES if interlace else [(0, 0, 1, 1)]:
        if x0 >= w and interlace:
            continue
        size = (((w - x0 + dx - 1) // dx) * planes * depth + 7) // 8
        for _ in range(y0, h, dy):
            out.append(rng.randrange(5))
            out += rng.randbytes(size) if rng.random() < 0.7 else bytes(size)
    return bytes(out)


def image(rng, w, h, depth, color, interlace, extra=(), raw=None):
    raw = scanlines(rng, w, h, depth, PLANES[color], interlace) if raw is None else raw
    data = zlib.compress(raw)
    cut = rng.randrange(len(data) + 1)
    parts = [chunk(b"IHDR", struct.pack("!2I5B", w, h, depth, color, 0, 0, interlace)), *extra]
    parts += [chunk(b"IDAT", data[:cut]), chunk(b"IDAT", data[cut:]), chunk(b"IEND", b"")]
    return b"\x89PNG\r\n\x1a\n" + b"".join(parts)


def show(module, data, **kw):
    w, h, rows, info = module.Reader(bytes=data).read(**kw)
    return w, h, [(type(r).__name__, r.tobytes() if hasattr(r, "tobytes") else bytes(r)) for r in rows], info


def pair(label, data, **kw):
    return label, lambda: show(png, data, **kw), lambda: show(port, data, **kw)


def flat(module, data):
    w, h, v, info = module.Reader(bytes=data).read_flat()
    return w, h, v.typecode, v.tobytes(), info


def cases():
    rng = random.Random(1)
    good = [(d, c) for c, ds in {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}.items() for d in ds]
    for depth, color in good:
        for interlace in (0, 1):
            extra = [chunk(b"PLTE", rng.randbytes(3 * 2**min(depth, 4)))] if color == 3 else []
            for _ in range(12):
                w, h = rng.randrange(1, 25), rng.randrange(1, 25)
                data = image(rng, w, h, depth, color, interlace, extra)
                yield pair(f"{w}x{h} depth {depth} type {color} interlace {interlace}", data)
            yield f"flat {depth} {color} {interlace}", lambda: flat(png, data), lambda: flat(port, data)
    for extra in [[(b"gAMA", struct.pack("!L", 45455))], [(b"tRNS", b"\0\1")], [(b"bKGD", b"\0\2")], [(b"tRNS", b"\1")],
                  [(b"pHYs", struct.pack("!LLB", 10, 20, 1))], [(b"sBIT", b"\3")], [(b"sBIT", b"\3\3")], [(b"gAMA", b"")],
                  [(b"tEXt", b"a\0b")], [(b"bKGD", b"")], [(b"pHYs", b"1")]]:
        yield pair(f"extra {extra}", image(rng, 4, 4, 8, 0, 0, [chunk(*e) for e in extra]))
    plte = chunk(b"PLTE", bytes(range(12)))
    for extra in [[plte, chunk(b"tRNS", b"\1\2")], [plte, chunk(b"tRNS", b"12345")], [chunk(b"tRNS", b"\1")], [], [plte, plte],
                  [chunk(b"PLTE", b"12")], [chunk(b"PLTE", b"")], [chunk(b"PLTE", bytes(300))], [plte, chunk(b"bKGD", b"\1")]]:
        yield pair("palette", image(rng, 4, 4, 2, 3, 0, extra))
    for depth in (0, 1, 3, 8, 16, 32):
        for color in range(8):
            head = chunk(b"IHDR", struct.pack("!2I5B", 1, 1, depth, color, 0, 0, 0))
            yield pair(f"header {depth} {color}", b"\x89PNG\r\n\x1a\n" + head + chunk(b"IDAT", zlib.compress(b"\0" * 9)) + chunk(b"IEND", b""))
    base = image(rng, 5, 5, 8, 2, 0)
    for n in (0, 4, 8, 12, 20, 33, 40, len(base) - 13, len(base) - 5, len(base) - 1):
        yield pair(f"cut at {n}", base[:n])
    for _ in range(60):
        broken = bytearray(base)
        broken[rng.randrange(len(base))] ^= 1 << rng.randrange(8)
        yield pair("one bit wrong", bytes(broken))
    wrong = base[:-1] + bytes([base[-1] ^ 1])
    yield pair("lenient", wrong, lenient=True)
    for size in (0, 1, 15, 16, 17, 32, 96, 100):
        yield pair(f"{size} bytes of data", image(rng, 5, 5, 8, 2, 0, raw=bytes(size)))
        yield pair(f"{size} bytes, interlaced", image(rng, 5, 5, 8, 2, 1, raw=bytes(size)))
    yield pair("filter 5", image(rng, 2, 1, 8, 0, 0, raw=b"\5ab"))
    yield pair("filter 5, interlaced", image(rng, 2, 1, 8, 0, 1, raw=b"\5a\0b"))
    for w, h in [(0, 3), (3, 0), (0, 0)]:
        for interlace in (0, 1):
            yield pair(f"size {w} {h} {interlace}", image(rng, w, h, 8, 0, interlace))
    yield "chunks", lambda: list(png.Reader(bytes=base).chunks()), lambda: list(port.Reader(bytes=base).chunks())
    for guess in (base, bytearray(base), array.array("B", base), io.BytesIO(base), 5):
        yield (f"guess {type(guess).__name__}", lambda: next(png.Reader(copy.copy(guess)).chunks()),
               lambda: next(port.Reader(copy.copy(guess)).chunks()))
    yield "no input", lambda: png.Reader(), lambda: port.Reader()


def benches():
    rng = random.Random(2)
    photo = image(rng, 128, 96, 8, 6, 0)
    laced = image(rng, 96, 96, 8, 2, 1)
    small = image(rng, 1, 1, 8, 0, 0)
    yield "Read 128 x 96 pixels with alpha", lambda: flat(png, photo), lambda: flat(port, photo)
    yield "Read 96 x 96 pixels, interlaced", lambda: flat(png, laced), lambda: flat(port, laced)
    yield "Read 1 pixel", lambda: flat(png, small), lambda: flat(port, small)
