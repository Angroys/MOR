import random

import numpy as np
from blurhash import blurhash as original

import mor_ffi

port = mor_ffi.load("blurhash")
TOLERANCE = 1e-14

LIBRARY = {
    "topic": "graphics",
    "purpose": "Short text placeholders for images",
    "license": "MIT",
    "url": "https://github.com/halcy/blurhash-python",
    "covers": "`blurhash_encode`, `blurhash_decode` and `blurhash_components`",
    "limits": "The base 83 and colour helpers are not offered. Linear output is compared with a tolerance of 1e-14. "
              "Part of the gain is a better method: the port computes each cosine once and not once per pixel.",
}


def picture(rng, w, h, lo=0, hi=255):
    a, b, c = (rng.uniform(1, 9) for _ in range(3))
    return [[[min(hi, max(lo, int(127 + 120 * np.sin(x / a + k) * np.cos(y / b) + rng.randrange(-8, 9) * (c > 5))))
              for k in range(3)] for x in range(w)] for y in range(h)]


def cases():
    rng = random.Random(1)
    hashes = ["LEHV6nWB2yk8pyo0adR*.7kCMdnj", "00TSUA", "000000", "L~TSUA~qfQ~q~q%MfQ%MfQfQfQfQ"]
    for i in range(45):
        w, h, nx, ny = rng.randrange(1, 14), rng.randrange(1, 14), rng.randrange(1, 10), rng.randrange(1, 10)
        image = picture(rng, w, h)
        yield (f"encode {w}x{h} {nx}x{ny}", lambda: original.blurhash_encode(image, nx, ny),
               lambda: port.blurhash_encode(image, nx, ny))
        lin = [[[rng.uniform(-0.2, 1.3) for _ in range(3)] for _ in range(w)] for _ in range(h)]
        yield (f"encode linear {w}x{h}", lambda: original.blurhash_encode(lin, nx, ny, True),
               lambda: port.blurhash_encode(lin, nx, ny, True))
        hashes.append(original.blurhash_encode(image, nx, ny))
    for text in hashes:
        w, h, punch = rng.randrange(0, 9), rng.randrange(0, 9), rng.choice([1.0, 0.5, 2.5, -1.0, 0])
        yield (f"decode {text[:20]}", lambda: original.blurhash_decode(text, w, h, punch),
               lambda: port.blurhash_decode(text, w, h, punch))
        yield (f"decode linear {text[:20]}", lambda: original.blurhash_decode(text, w, h, punch, True),
               lambda: port.blurhash_decode(text, w, h, punch, True))
        yield f"size {text[:20]}", lambda: original.blurhash_components(text), lambda: port.blurhash_components(text)
    for text in ["", "00TSU", "00TSUAA", "00 SUA", "é0TSUA", "0\"TSUA", "L00000"]:
        yield f"bad {text!r}", lambda: original.blurhash_decode(text, 3, 2), lambda: port.blurhash_decode(text, 3, 2)
        yield f"size {text!r}", lambda: original.blurhash_components(text), lambda: port.blurhash_components(text)
    rgba = [[[1, 2, 3, 4], [250, 6, 7, 8]], [[9, 90, 91, 92], [3, 4, 5, 6]]]
    odd = [[[1, 2, 3], [4, 5, 6]], [[7, 8, 9]]]
    wide = [[[1, 2, 3]], [[7, 8, 9], [1, 1, 1]]]
    array = np.array(picture(rng, 6, 5), dtype=np.uint8)
    floats = [[[300, -20, 12.5], [0.5, 254.9, 1]]]
    for label, image in [("rgba", rgba), ("short row", odd), ("long row", wide), ("numpy", array), ("floats", floats),
                         ("empty", []), ("empty row", [[]]), ("two values", [[[1, 2]]])]:
        yield label, lambda: original.blurhash_encode(image), lambda: port.blurhash_encode(image)
    for n in (0, 10):
        yield f"components {n}", lambda: original.blurhash_encode(rgba, n, 1), lambda: port.blurhash_encode(rgba, n, 1)
        yield f"components y {n}", lambda: original.blurhash_encode(rgba, 1, n), lambda: port.blurhash_encode(rgba, 1, n)


def benches():
    rng = random.Random(2)
    image = picture(rng, 32, 32)
    text = original.blurhash_encode(image)
    yield ("Encode a 32 x 32 image, 4 x 4 components", lambda: original.blurhash_encode(image),
           lambda: port.blurhash_encode(image))
    yield ("Decode to 32 x 32 pixels", lambda: original.blurhash_decode(text, 32, 32),
           lambda: port.blurhash_decode(text, 32, 32))
    yield ("Decode to 1 pixel, 1 component", lambda: original.blurhash_decode("00TSUA", 1, 1),
           lambda: port.blurhash_decode("00TSUA", 1, 1))
