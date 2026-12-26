import io
import random
import struct
import tempfile

import filetype
import mor_ffi

port = mor_ffi.load("filetype")

LIBRARY = {
    "topic": "formats",
    "purpose": "The type of a file from its first bytes",
    "license": "MIT",
    "url": "https://github.com/h2non/filetype.py",
    "covers": "`guess`, `guess_mime`, `guess_extension`, `match`, `get_type`, the `image_match` and `is_image` families for all "
              "groups and all 79 file types, from bytes, paths and files",
    "limits": "No own types: `add_type` and the second argument of `match` are missing. Data with more than 900 Zstandard "
              "frames that hold no data is refused, where the original fails with a RecursionError.",
}
GROUPS = ("image", "audio", "video", "font", "document", "archive")
OLE = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"


def at(*parts, size=0):
    data = bytearray(size)
    for place, part in parts:
        data[len(data):] = bytes(max(0, place + len(part) - len(data)))
        data[place:place + len(part)] = part
    return bytes(data)


def box(brand, *compatible, size=None):
    body = b"ftyp" + brand + b"\0\0\0\1" + b"".join(compatible)
    return struct.pack(">I", len(body) + 4 if size is None else size) + body


def png(*names):
    return b"\x89PNG\r\n\x1a\n" + b"".join(struct.pack(">I", n) + name + bytes(n + 4) for name, n in names)


def zipped(*names):
    return b"".join(b"PK\3\4" + bytes(26) + name + bytes(gap) for name, gap in names)


SAMPLES = [
    b"AC1015", b"gimp xcf v011", b"\xff\xd8\xff\xe0\0\x10JFIF", at((0, b"\0\0\0\x0cjP  "), (16, b"ftypjp2 "), size=60),
    png((b"IHDR", 13), (b"acTL", 8), (b"IDAT", 4)), png((b"IHDR", 13), (b"IDAT", 4), (b"acTL", 8)), png((b"IHDR", 13)), b"\x89PNG",
    b"GIF89a", b"RIFF1234WEBPVP8 ", b"RIFF1234WEBP", b"II*\0\x08\0\0\0\0\0\0", b"MM\0*\0\0\0\x08\0\0", b"II*\0\x10\0\0\0CR\2\0", b"BM123",
    b"II\xbc\1", b"8BPS\0\1", b"\0\0\1\0\1\0", box(b"heic"), box(b"mif1", b"mif1", b"heic"), box(b"msf1", b"abcd"), box(b"avif"),
    box(b"mif1", b"avif", b"heic"), at((128, b"DICM"), size=140), at((128, b"DICM"), size=132), b"\xff\xf1\x50", b"\xff\xf9\x50",
    b"MThd\0\0", b"ID3\3", b"\xff\xfb\x90", b"\xff\xf3\x90", b"\xff\xf2", box(b"M4A "), b"M4A 1234567", b"OggS\0", b"fLaC\0", b"RIFF1234WAVEfmt",
    b"#!AMR\n123456", b"#!AMR\n", b"FORM1234AIFF", b"ftyp3gp5", box(b"isom", b"iso2"), box(b"abcd", b"mp42"), box(b"abcd", b"efgh"),
    box(b"mp42", size=4000), box(b"mp42", size=0), box(b"ab\xffd", b"i\xffso", b"isom"), b"\0\0\0\x1cftypM4V 12345", b"\x1aE\xdf\xa3\x42\x82\x88matroska",
    b"\x1aE\xdf\xa3" + bytes(40) + b"\x42\x82\x84webm", b"\x1aE\xdf\xa3 webm", box(b"qt  "), b"RIFF1234AVI LIST", b"0&\xb2u\x8ef\xcf\x11\xa6\xd9\0",
    b"\0\0\1\xba", b"\0\0\1\xc0", b"FLV\1", b"wOFF\0\1\0\0", b"wOFFOTTO", b"wOF2true", b"wOF2abcd", b"\0\1\0\0\0", b"OTTO\0",
    at((0, OLE), (512, b"\xec\xa5\xc1\0"), size=600), at((0, OLE), (512, b"\x09\x08\x10\0\0\6\5\0"), size=521), at((0, OLE), size=3000),
    at((0, OLE), (2080, b"\0\n\0\0\0MSWordDoc\0\x10\0\0\0Word.Document.8\0\xf49\xb2q"), size=2200),
    at((0, OLE), (2100, b"\0\n\0\0\0MSWordDoc\0\x10\0\0\0Word.Document.8\0\xf49\xb2q"), size=2300),
    at((0, OLE), (512, b"\xfd\xff\xff\xff\1\1\2"), size=600), at((0, OLE), (512, b"\xfd\xff\xff\xff\1\1\1"), size=600),
    at((0, OLE), (1700, b"\xe2\0\0\0\\\0p\0\4\0\0Calc"), size=2200), at((0, OLE), (512, b"\xa0F\x1d\xf0"), size=600),
    at((0, OLE), (512, b"\0n\x1e\xf0"), size=525), at((0, OLE), (512, b"\x0f\0\xe8\3"), size=524), at((0, OLE), (512, b"\xec\xa5\xc1\0"), size=516),
    at((0, OLE), (2072, b"\0\xb9)\xe8\x11\0\0\0MS PowerPoint 97"), size=2200),
    zipped((b"word/document.xml", 9)), zipped((b"[Content_Types].xml", 300), (b"_rels/.rels", 90), (b"xl/workbook.xml", 5)),
    zipped((b"[Content_Types].xml", 300), (b"_rels/.rels", 90), (b"docProps/app.xml", 9), (b"docProps/core.xml", 9), (b"ppt/a", 5)),
    zipped((b"[Content_Types].xml", 1), (b"a", 1), (b"b", 1), (b"c", 1), (b"d", 1), (b"ppt/a", 5)),
    zipped((b"docProps/app.xml", 5990), (b"word/a", 5)), zipped((b"docProps/app.xml", 5900), (b"word/a", 5)), zipped((b"other", 5), (b"word/a", 5)),
    zipped((b"mimetypeapplication/vnd.oasis.opendocument.text", 5)), zipped((b"mimetypeapplication/vnd.oasis.opendocument.spreadsheet", 5)),
    zipped((b"mimetypeapplication/vnd.oasis.opendocument.presentation", 0)), zipped((b"mimetypeapplication/epub+zip", 5)),
    b"PK\5\6" + bytes(18), b"PK\7\x08", b"PK\3\6", b"PK\1\2", b"\xce\xb2\xcf\x81", b"\xed\xab\xee\xdb\3", at((257, b"ustar"), size=512),
    at((257, b"ustar")), b"Rar!\x1a\7\0", b"Rar!\x1a\7\1\0", b"Rar!\x1a\7\2", b"\x1f\x8b\x08\0", b"BZh91AY", b"7z\xbc\xaf\x27\x1c\0", b"%PDF-1.4",
    b"\xef\xbb\xbf%PDF-1.4", b"MZ\x90", b"CWS\5", b"FWS\5", b"{\\rtf1", b"NES\x1a", b"Cr24", b"Cr2", b"MSCF\0", b"ISc(", at((8, b"\2\0\1"), (34, b"LP")),
    at((8, b"\1\0\0"), (34, b"LP"), size=40), at((8, b"\2\0\3"), (34, b"LP")), b"%!PS", b"\xfd7zXZ\0", b"SQLite format 3\0", b"!<arch>\ndebian-binary",
    b"!<arch>\nother", b"\x1f\xa0", b"\x1f\x9d\x90", b"\x89LZO\0\r\n\x1a\n", b"LZIP\1", b"\x7fELF" + bytes(60), b"\x7fELF" + bytes(20),
    b"\4\"M\x18", b"\x28\xb5\x2f\xfd\0", b"\x22\xb5\x2f\xfd", b"\x29\xb5\x2f\xfd", b"\x50\x2a\x4d\x18\2\0\0\0ab\x28\xb5\x2f\xfd",
    b"\x5f\x2a\x4d\x18\0\0\0\0" * 20 + b"\x28\xb5\x2f\xfd", b"\x50\x2a\x4d\x18\xff\0\0\0ab", b"\x50\x2a\x4d\x18\0\0\0\0", b"\0asm\1\0\0\0", b"\0asm\2\0\0\0",
]


def look(module, data):
    def show(kind):
        return kind and (kind.mime, kind.extension)
    groups = [show(getattr(module, name + "_match")(data)) for name in GROUPS]
    return [show(module.guess(data)), module.guess_mime(data), module.guess_extension(data), show(module.match(data)), groups,
            [getattr(module, "is_" + name)(data) for name in GROUPS]]


def cases():
    rng = random.Random(1)
    for data in [b"", b"\0", b"plain text", *SAMPLES]:
        yield f"{len(data)} {data[:20]!r}", lambda: look(filetype, data), lambda: look(port, data)
        other = bytearray(data)
        for _ in range(rng.randrange(1, 3)):
            if other:
                other[rng.randrange(min(len(other), rng.choice([4, 12, 40, 5000])))] = rng.choice([0, 1, 2, 3, 0x20, 0x4d, 0xff, rng.randrange(256)])
        other = bytes(other) + rng.randbytes(rng.choice([0, 0, 5, 100, 9000]))
        yield f"changed {len(other)} {other[:20]!r}", lambda: look(filetype, other), lambda: look(port, other)
        short = data[:rng.randrange(len(data) + 1)]
        yield f"cut {len(short)} {short[:20]!r}", lambda: look(filetype, short), lambda: look(port, short)
    for _ in range(100):
        data = rng.randbytes(rng.randrange(1, 300))
        yield f"random {data[:20]!r}", lambda: look(filetype, data), lambda: look(port, data)
    for kind in (bytearray, memoryview, io.BytesIO):
        yield f"input {kind.__name__}", lambda: look(filetype, kind(SAMPLES[9])), lambda: look(port, kind(SAMPLES[9]))
    with tempfile.NamedTemporaryFile() as f:
        f.write(SAMPLES[2] + bytes(9000))
        f.flush()
        yield "path", lambda: look(filetype, f.name), lambda: look(port, f.name)
    for bad in (5, ["a"], "/"):
        yield f"input {bad!r}", lambda: look(filetype, bad), lambda: look(port, bad)
    frames = b"\x50\x2a\x4d\x18\0\0\0\0" * 1024
    yield "1024 empty frames", lambda: look(filetype, frames), lambda: look(port, frames)
    names = [k.extension for k in filetype.types] + ["txt", "", None]
    mimes = [k.mime for k in filetype.types] + ["text/plain", "", None]
    yield ("extensions", lambda: [(filetype.is_extension_supported(n), show(filetype.get_type(ext=n))) for n in names],
           lambda: [(port.is_extension_supported(n), show(port.get_type(ext=n))) for n in names])
    yield ("MIME types", lambda: [(filetype.is_mime_supported(n), show(filetype.get_type(mime=n))) for n in mimes],
           lambda: [(port.is_mime_supported(n), show(port.get_type(mime=n))) for n in mimes])


def show(kind):
    return kind and (kind.mime, kind.extension)


def benches():
    rng = random.Random(2)
    files = {
        "jpg": b"\xff\xd8\xff\xe0\0\x10JFIF\0" + rng.randbytes(8000), "png": png((b"IHDR", 13), (b"IDAT", 7000)), "mp4": box(b"isom", b"iso2", b"mp41") + rng.randbytes(8000),
        "pdf": b"%PDF-1.7\n" + rng.randbytes(8000), "docx": zipped((b"[Content_Types].xml", 1200), (b"_rels/.rels", 600), (b"word/document.xml", 6000)),
        "zip": zipped((b"photos/one.txt", 8000)), "text": b"Dear reader,\n" * 600}
    mixed = list(files.values())
    yield ("Types of 7 different files", lambda: [filetype.guess_mime(d) for d in mixed], lambda: [port.guess_mime(d) for d in mixed])
    yield "A JPEG image", lambda: filetype.guess_extension(files["jpg"]), lambda: port.guess_extension(files["jpg"])
    yield "A text file, which matches no type", lambda: filetype.guess(files["text"]), lambda: port.guess(files["text"])
