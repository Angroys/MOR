import random

import webcolors

import mor_ffi

port = mor_ffi.load("webcolors")

LIBRARY = {
    "topic": "graphics",
    "purpose": "Colour names and values for the web",
    "license": "BSD-3-Clause",
    "url": "https://github.com/ubernostrum/webcolors",
    "covers": "`name_to_hex`, `name_to_rgb`, `hex_to_name`, `hex_to_rgb`, `rgb_to_name`, `rgb_to_hex`, `normalize_hex`, "
              "`html5_parse_simple_color` and `html5_parse_legacy_color`",
    "limits": "The functions with percentages are not offered. **Most single lookups are slower**, because the call "
              "from Python into Blood costs more than the lookup. The gain is in `html5_parse_legacy_color` and in "
              "`names_to_rgb`, a function for whole lists that the original does not have.",
}
SPECS = ["html4", "css2", "css21", "css3"]


def pair(name, *args):
    return f"{name}{args!r}", lambda: getattr(webcolors, name)(*args), lambda: getattr(port, name)(*args)


def cases():
    rng = random.Random(1)
    for name in webcolors.names("css3"):
        for spec in SPECS:
            yield pair("name_to_hex", name, spec)
            yield pair("hex_to_name", webcolors.name_to_hex(name), spec)
        yield pair("name_to_rgb", name.title())
        yield pair("html5_parse_legacy_color", f" {name.upper()}\t")
    for bad in ["", "blac", "blackk", "é", "blac\u212a", "zzz", " red", "red\n"]:
        yield pair("name_to_rgb", bad)
        yield pair("html5_parse_legacy_color", bad)
    yield pair("name_to_hex", "red", "css9")
    yield pair("hex_to_name", "#ff0000", "css9")
    for text in ["#fff", "#FFF", "#0099Cc", "#0099cc\n", "#0099cc\n\n", "0099cc", "#0099gg", "#12", "#12345", "#1234567",
                 "", "#", "#é12", "##12", " #123", "#12345\n", "#123\n"]:
        for name in ["hex_to_rgb", "normalize_hex", "hex_to_name", "html5_parse_simple_color", "html5_parse_legacy_color"]:
            yield pair(name, text)
    for rgb in [(270, -20, 0), (0, 0, 0), (255, 255, 255), (10**30, -10**30, 5), (1, 2), (1, 2, 3, 4), (300.5, -0.5, 7),
                (1.5, 2, 3)] + [tuple(rng.randrange(-5, 262) for _ in range(3)) for _ in range(60)]:
        yield pair("rgb_to_hex", rgb)
        yield pair("rgb_to_name", rgb)
    yield pair("html5_parse_legacy_color", "transparent")
    yield pair("html5_parse_legacy_color", " TransParent ")
    yield pair("html5_parse_legacy_color", 5)
    alphabet = "0123456789abcdefABCDEF" * 2 + "#0gz é€😀\t.\ud800"
    for _ in range(500):
        n = rng.choice([1, 2, 3, 4, 5, 6, 7, 9, 12, 24, 27, 40, 126, 127, 128, 129, 131, 200])
        text = rng.choice(["", "#", "##"]) + rng.choice(["", "000"]) + "".join(rng.choice(alphabet) for _ in range(n))
        yield pair("html5_parse_legacy_color", text)
    names = webcolors.names("css3")
    yield "names_to_rgb", lambda: [webcolors.name_to_rgb(n) for n in names], lambda: port.names_to_rgb(names)


def benches():
    rng = random.Random(2)
    names = [rng.choice(webcolors.names("css3")) for _ in range(1000)]
    values = [webcolors.name_to_hex(n) for n in names]
    old = ["".join(rng.choice("0123456789abcdefxyz") for _ in range(12)) for _ in range(300)]
    yield ("Look up 1,000 names, one call each", lambda: [webcolors.name_to_rgb(n) for n in names],
           lambda: [port.name_to_rgb(n) for n in names])
    yield ("Find the names of 1,000 values, one call each", lambda: [webcolors.hex_to_name(v) for v in values],
           lambda: [port.hex_to_name(v) for v in values])
    yield ("Parse 300 old HTML colours", lambda: [webcolors.html5_parse_legacy_color(v) for v in old],
           lambda: [port.html5_parse_legacy_color(v) for v in old])
    yield ("Look up 1,000 names, in one call with Blood", lambda: [webcolors.name_to_rgb(n) for n in names],
           lambda: port.names_to_rgb(names))
