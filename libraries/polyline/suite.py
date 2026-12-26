import random

import polyline
import mor_ffi

port = mor_ffi.load("polyline")

LIBRARY = {
    "topic": "geo",
    "purpose": "Google's compact text for a route",
    "license": "MIT",
    "url": "https://github.com/frederickjansen/polyline",
    "covers": "`encode` and `decode`, with `precision` and `geojson`",
    "limits": "Precision from 0 to 15, ASCII text, and numbers that fit in 64 bits. Very large whole numbers are rounded to "
              "a float first.",
}


def route(rng, n):
    lat, lon = rng.uniform(-80, 80), rng.uniform(-170, 170)
    points = []
    for _ in range(n):
        lat += rng.uniform(-0.01, 0.01)
        lon += rng.uniform(-0.01, 0.01)
        points.append((lat, lon))
    return points


def cases():
    rng = random.Random(1)
    routes = [[], [(0, 0)], [(0, 0), (1, 0)], [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)], [(1, 2, 3), (4, 5, 6)],
              [(1,)], [(float("nan"), 0)], [(0, float("inf"))], [(0.000005, -0.000005)], [(-0.000015, 0.000025)],
              [[1.5, 2.5]], [(1e9, -1e9)], [(1e300, 0)], ["ab"]]
    routes += [route(rng, rng.randrange(1, 60)) for _ in range(60)]
    routes += [[(rng.randrange(-200000, 200000) / 2e5, rng.randrange(-200000, 200000) / 2e5) for _ in range(9)]
               for _ in range(30)]
    texts = ["", "?", "??", "_p~iF~ps|U", "_p~iF", "~~~~", " !", "a b c d", "é?", "~" * 20 + "?", "\x7f\x01\0\0"]
    for r in routes:
        for precision in (5, 6, 0):
            for geojson in (False, True):
                yield (f"encode {str(r)[:40]} {precision} {geojson}", lambda: polyline.encode(r, precision, geojson),
                       lambda: port.encode(r, precision, geojson))
        try:
            texts.append(polyline.encode(r))
        except Exception:
            pass
    texts += ["".join(chr(rng.randrange(63, 127)) for _ in range(rng.randrange(1, 30))) for _ in range(60)]
    for t in texts:
        for precision, geojson in ((5, False), (6, True)):
            yield (f"decode {t[:30]!r} {precision}", lambda: polyline.decode(t, precision, geojson),
                   lambda: port.decode(t, precision, geojson))


def benches():
    rng = random.Random(2)
    points, short = route(rng, 1000), route(rng, 2)
    text = polyline.encode(points)
    yield "Encode a route of 1,000 points", lambda: polyline.encode(points), lambda: port.encode(points)
    yield "Decode a route of 1,000 points", lambda: polyline.decode(text), lambda: port.decode(text)
    yield "Encode 2 points", lambda: polyline.encode(short), lambda: port.encode(short)
