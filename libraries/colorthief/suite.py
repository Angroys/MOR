import io
import random

import colorthief as original
from PIL import Image

import mor_ffi

port = mor_ffi.load("colorthief")

LIBRARY = {
    "topic": "graphics",
    "purpose": "The main colours of an image",
    "license": "BSD-3-Clause",
    "url": "https://github.com/fengsp/color-thief-py",
    "covers": "`ColorThief(file)` with `get_color` and `get_palette`",
    "limits": "Pillow still opens the image, in both versions, and its time is included. The class `MMCQ` is not offered "
              "on its own.",
}


def picture(rng, w, h, kinds, noise):
    colors = [tuple(rng.randrange(256) for _ in range(3)) + (rng.choice([255, 255, 255, 124, 125]),) for _ in range(kinds)]
    img = Image.new("RGBA", (w, h))
    data = []
    for i in range(w * h):
        c = colors[min(kinds - 1, int(rng.random() ** 2 * kinds))]
        data.append(tuple(max(0, min(255, v + rng.randint(-noise, noise))) for v in c[:3]) + c[3:])
    img.putdata(data)
    return png(img)


def png(img):
    f = io.BytesIO()
    img.save(f, "PNG")
    return f.getvalue()


def cases():
    rng = random.Random(1)
    files = [picture(rng, rng.randrange(1, 40), rng.randrange(1, 40), rng.randrange(1, 40), rng.choice([0, 0, 5, 60]))
             for _ in range(60)]
    for mode, color in [("RGB", (1, 2, 3)), ("L", 200), ("L", 251), ("RGB", (255, 255, 255)), ("RGBA", (9, 9, 9, 0))]:
        files.append(png(Image.new(mode, (5, 4), color)))
    for k, data in enumerate(files):
        for count in (2, 5, rng.randrange(3, 30), 256 if k % 8 == 0 else 10):
            q = rng.choice([1, 1, 2, 10, 5000])
            yield (f"palette {k} {count} {q}", lambda: original.ColorThief(io.BytesIO(data)).get_palette(count, q),
                   lambda: port.ColorThief(io.BytesIO(data)).get_palette(count, q))
        yield (f"color {k}", lambda: original.ColorThief(io.BytesIO(data)).get_color(),
               lambda: port.ColorThief(io.BytesIO(data)).get_color())
    for count, q in [(1, 1), (257, 1), (0, 1), (5, 0), (5, -1)]:
        yield (f"refused {count} {q}", lambda: original.ColorThief(io.BytesIO(files[0])).get_palette(count, q),
               lambda: port.ColorThief(io.BytesIO(files[0])).get_palette(count, q))
    yield "not an image", lambda: original.ColorThief(io.BytesIO(b"x")), lambda: port.ColorThief(io.BytesIO(b"x"))


def benches():
    rng = random.Random(2)
    a = original.ColorThief(io.BytesIO(picture(rng, 200, 150, 30, 20)))
    b = port.ColorThief(io.BytesIO(picture(random.Random(2), 200, 150, 30, 20)))
    small = picture(rng, 4, 4, 2, 0)
    c, d = original.ColorThief(io.BytesIO(small)), port.ColorThief(io.BytesIO(small))
    yield "Palette of 10 colours, 200 x 150 pixels", lambda: a.get_palette(10, 1), lambda: b.get_palette(10, 1)
    yield "Main colour with default quality", lambda: a.get_color(), lambda: b.get_color()
    yield "Main colour of 4 x 4 pixels", lambda: c.get_color(1), lambda: d.get_color(1)
