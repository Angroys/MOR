import math
import random

import tripy
import mor_ffi

port = mor_ffi.load("tripy")

LIBRARY = {
    "topic": "geo",
    "purpose": "Triangles for a polygon",
    "license": "MIT",
    "url": "https://github.com/linuxlewis/tripy",
    "covers": "`earclip` and `calculate_total_area`",
    "limits": "Same method and same order of triangles as the original, also where it gives up on a polygon that crosses "
              "itself. No NaN, infinity or whole numbers over 2^25. Compared on Python 3.11: newer versions add floats up "
              "in another way, which can change the last digit of the original.",
}


def star(rng, n, whole=False):
    points = []
    for i in range(n):
        r = rng.uniform(1, 9)
        x, y = r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)
        points.append((round(x * 9), round(y * 9)) if whole else (x, y))
    return points[::-1] if rng.random() < 0.5 else points


def cases():
    rng = random.Random(1)
    shapes = [[], [(0, 0)], [(0, 0), (1, 1)], [(0, 0), (1, 1), (2, 2)], [(0, 1), (-1, 0), (0, -1), (1, 0)],
              [(0, 0), (4, 0), (1, 1), (0, 4)], [(0, 0), (2, 2), (2, 0), (0, 2)], [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1)],
              [(0, 0, 1), (1, 0, 1), (1, 1, 1)], [(0, 0), (1, 0), (1, 0), (1, 1), (0, 1)], [[0, 0], [1, 0], [1, 1]],
              [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)], [(float("nan"), 0), (1, 0), (1, 1)]]
    for _ in range(50):
        shapes += [star(rng, rng.randrange(3, 40)), star(rng, rng.randrange(3, 25), True)]
        shapes += [[(rng.randrange(6), rng.randrange(6)) for _ in range(rng.randrange(3, 12))]]
    for s in shapes:
        yield f"{str(s)[:50]}", lambda: tripy.earclip(s), lambda: port.earclip(s)
        try:
            t = tripy.earclip(s)
        except Exception:
            continue
        yield f"area {str(s)[:50]}", lambda: tripy.calculate_total_area(t), lambda: port.calculate_total_area(t)


def benches():
    rng = random.Random(2)
    big, small = star(rng, 200), star(rng, 5)
    triangles = tripy.earclip(big)
    yield "Polygon with 200 corners", lambda: tripy.earclip(big), lambda: port.earclip(big)
    yield "Polygon with 5 corners", lambda: tripy.earclip(small), lambda: port.earclip(small)
    yield ("Area of 198 triangles", lambda: tripy.calculate_total_area(triangles),
           lambda: port.calculate_total_area(triangles))
