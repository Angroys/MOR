import random

from pixelmatch import pixelmatch as original

import mor_ffi

port = mor_ffi.load("pixelmatch").pixelmatch

LIBRARY = {
    "topic": "graphics",
    "purpose": "Compare two screenshots and mark the differences",
    "license": "ISC",
    "url": "https://github.com/whtsky/pixelmatch-py",
    "covers": "`pixelmatch` with all its options, on raw RGBA data",
    "limits": "The PIL helper in `pixelmatch.contrib` is not included. Image values and colours must be whole numbers "
              "from 0 to 255, and `alpha` must be from 0 to 1.",
}


def screen(rng, w, h):
    """Flat areas with soft edges, like a screenshot."""
    px = [[255, 255, 255, 255] for _ in range(w * h)]
    for _ in range(rng.randrange(1, 6)):
        x0, y0 = rng.randrange(w), rng.randrange(h)
        x1, y1 = rng.randrange(x0, w) + 1, rng.randrange(y0, h) + 1
        c = [rng.randrange(256) for _ in range(3)] + [rng.choice([255, 255, 255, 128, 0])]
        for y in range(y0, y1):
            for x in range(x0, x1):
                soft = x in (x0, x1 - 1) or (x + y) % 7 == 0
                px[y * w + x] = [(v + 255) // 2 for v in c[:3]] + c[3:] if soft else list(c)
    return px


def changed(rng, px, share):
    out = [list(p) for p in px]
    for p in out:
        if rng.random() < share:
            k = rng.randrange(4)
            p[k] = max(0, min(255, p[k] + rng.choice([-200, -60, -9, 9, 60, 200])))
    return out


def flat(px):
    return [v for p in px for v in p]


def run(f, a, b, w, h, out, **kw):
    out = out.copy() if out is not None else None
    return f(a, b, w, h, out, **kw), out


def cases():
    rng = random.Random(1)
    for i in range(140):
        w, h = rng.randrange(1, 18), rng.randrange(1, 18)
        px = screen(rng, w, h)
        a = flat(px)
        b = flat(rng.choice([changed(rng, px, 0.2), screen(rng, w, h), changed(rng, px, 0.02), px]))
        if i % 3 == 0:
            a, b = bytes(a), bytes(b)
        out = rng.choice([None, [0] * len(a), bytearray(len(a)), [7] * len(a)])
        kw = {"threshold": rng.choice([0, 0.05, 0.1, 0.5, 1]), "includeAA": rng.random() < 0.3,
              "alpha": rng.choice([0, 0.1, 0.5, 1]), "diff_mask": rng.random() < 0.3, "fail_fast": rng.random() < 0.15,
              "aa_color": (1, 2, 3), "diff_color": tuple(rng.randrange(256) for _ in range(3))}
        yield (f"{w}x{h} #{i}", lambda: run(original, a, b, w, h, out, **kw), lambda: run(port, a, b, w, h, out, **kw))
        yield f"{w}x{h} #{i} defaults", lambda: original(a, b, w, h), lambda: port(a, b, w, h)
    a = [1] * 16
    for label, args in {"lengths differ": (a, a[:12], 2, 2), "wrong size": (a, a, 3, 2), "wrong output": (a, a, 2, 2, [0]),
                        "empty": ([], [], 0, 0), "empty output": (a, a, 2, 2, [])}.items():
        yield label, lambda: original(*args), lambda: port(*args)


def benches():
    rng = random.Random(2)
    px = screen(rng, 100, 80)
    a, b = flat(px), flat(changed(rng, px, 0.05))
    out = [0] * len(a)
    ab, bb = bytes(a), bytes(b)
    small = flat(screen(rng, 4, 4))
    yield ("Compare 100 x 80 pixels, 5% changed, and draw the result", lambda: original(a, b, 100, 80, out),
           lambda: port(a, b, 100, 80, out))
    yield "The same as bytes, without drawing", lambda: original(ab, bb, 100, 80), lambda: port(ab, bb, 100, 80)
    yield ("Two equal images of 4 x 4 pixels", lambda: original(small, small, 4, 4), lambda: port(small, small, 4, 4))
