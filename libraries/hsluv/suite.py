import array
import random

import hsluv

import mor_ffi

port = mor_ffi.load("hsluv")
TOLERANCE = 1e-13

LIBRARY = {
    "topic": "graphics",
    "purpose": "Colours with even lightness",
    "license": "MIT",
    "url": "https://github.com/hsluv/hsluv-python",
    "covers": "Conversions between RGB, hexadecimal, LCh, HSLuv and HPLuv",
    "limits": "The steps through XYZ and Luv are not offered. Results are compared with a tolerance of 1e-13. An input "
              "whose result is not a finite number is refused. `rgb_to_hsluv_many` converts a whole array in one call, "
              "which the original does not have.",
}
NAMES = ["rgb_to_hsluv", "rgb_to_hpluv", "rgb_to_lch"]
BACK = ["hsluv_to_rgb", "hpluv_to_rgb", "hsluv_to_hex", "hpluv_to_hex", "hsluv_to_lch", "hpluv_to_lch"]


def pair(name, value):
    return f"{name} {value!r}", lambda: getattr(hsluv, name)(value), lambda: getattr(port, name)(value)


def cases():
    rng = random.Random(1)
    colors = [(0, 0, 0), (1, 1, 1), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0.5, 0.5, 0.5), (1e-9, 0, 0), (1e-5, 1e-5, 0)]
    colors += [tuple(rng.random() for _ in range(3)) for _ in range(150)]
    colors += [tuple(rng.randrange(256) / 255 for _ in range(3)) for _ in range(100)]
    for rgb in colors:
        for name in NAMES:
            yield pair(name, rgb)
        yield pair("rgb_to_hex", rgb)
    for _ in range(200):
        hsl = rng.uniform(0, 360), rng.uniform(0, 100), rng.uniform(0, 100)
        for name in BACK:
            yield pair(name, hsl)
        lch = hsl[2], hsl[1], hsl[0]
        for name in ("lch_to_rgb", "lch_to_hsluv", "lch_to_hpluv"):
            yield pair(name, lch)
    for hsl in [(0, 0, 100), (10, 50, 100), (10, 50, 0), (10, 50, 1e-9), (370, 100, 50), (-20, 100, 50), (10, 160, 50),
                (10, 50, 99.99999999), (200, 100, 7.9)]:
        for name in BACK:
            yield pair(name, hsl)
    for text in ["#ffffff", "#000000", "#12aBf3", "#fff", "", "#zzzzzz", "123456", "#1234567", "#12345"]:
        for name in ("hex_to_rgb", "hex_to_hsluv", "hex_to_hpluv"):
            yield pair(name, text)
    yield pair("rgb_to_hsluv", (1, 2))
    yield pair("rgb_to_hsluv", "abc")
    flat = [v for rgb in colors for v in rgb]
    yield ("many", lambda: [v for rgb in colors for v in hsluv.rgb_to_hsluv(rgb)],
           lambda: list(port.rgb_to_hsluv_many(array.array("d", flat))))


def benches():
    rng = random.Random(2)
    colors = [tuple(rng.random() for _ in range(3)) for _ in range(500)]
    hsl = [hsluv.rgb_to_hsluv(c) for c in colors]
    texts = [hsluv.rgb_to_hex(c) for c in colors]
    flat = array.array("d", [v for c in colors for v in c])
    yield ("Convert 500 colours to HSLuv, one call each", lambda: [hsluv.rgb_to_hsluv(c) for c in colors],
           lambda: [port.rgb_to_hsluv(c) for c in colors])
    yield ("Convert 500 HSLuv colours to hexadecimal", lambda: [hsluv.hsluv_to_hex(c) for c in hsl],
           lambda: [port.hsluv_to_hex(c) for c in hsl])
    yield ("Read 500 hexadecimal colours", lambda: [hsluv.hex_to_rgb(c) for c in texts],
           lambda: [port.hex_to_rgb(c) for c in texts])
    yield ("Convert 500 colours, in one call with Blood",
           lambda: [v for c in colors for v in hsluv.rgb_to_hsluv(c)], lambda: list(port.rgb_to_hsluv_many(flat)))
