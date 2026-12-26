import math
import random

import asciichartpy

import mor_ffi

port = mor_ffi.load("asciichartpy")
nan = math.nan

LIBRARY = {
    "topic": "graphics",
    "purpose": "Line charts in the terminal",
    "license": "MIT",
    "url": "https://github.com/kroitor/asciichart",
    "covers": "`plot` with all its settings, and the colours",
    "limits": "`format` must hold one number such as `{:8.2f}`, with ASCII text around it. Refuses values of 2 ** 53 or "
              "more, a negative `height`, an `offset` below 1 and charts of 100 million characters or more.",
}


def pair(label, series, cfg=None):
    return label, lambda: asciichartpy.plot(series, cfg), lambda: port.plot(series, cfg)


def walk(rng, n, whole, gaps):
    v, out = rng.uniform(-20, 20), []
    for _ in range(n):
        v += rng.uniform(-4, 4)
        out.append(nan if rng.random() < gaps else round(v) if whole else v)
    return out


def cases():
    rng = random.Random(1)
    for i in range(400):
        whole, gaps = rng.random() < 0.4, rng.choice([0, 0, 0.2, 0.7])
        one = walk(rng, rng.randrange(1, 60), whole, gaps)
        many = [walk(rng, rng.randrange(1, 40), whole, gaps) for _ in range(rng.randrange(1, 5))]
        cfg = {}
        if rng.random() < 0.6:
            cfg["height"] = rng.choice([0, 1, 4, 7.5, 20])
        if rng.random() < 0.3:
            cfg["min"] = rng.choice([0, -5, 3.3, -100])
        if rng.random() < 0.3:
            cfg["max"] = rng.choice([0, 25, 3.3, 100.5])
        if rng.random() < 0.3:
            cfg["offset"] = rng.choice([1, 2, 5, 12])
        if rng.random() < 0.3:
            cfg["format"] = rng.choice(["{:8.0f}", "{:.3f}", "$ {:6.1f} |", "{:12.4f}  "])
        if rng.random() < 0.4:
            cfg["colors"] = rng.choice([[asciichartpy.red], [asciichartpy.blue, None, asciichartpy.green]])
        if rng.random() < 0.1:
            cfg["symbols"] = list("+|<>-LrnJ!")
        yield pair(f"one {i} {cfg}", one, cfg)
        yield pair(f"many {i} {cfg}", many, cfg)
    for label, series, cfg in [
        ("empty", [], None), ("nan", [nan, nan], None), ("nan lists", [[nan], [nan]], None), ("empty lists", [[], []], None),
        ("first empty", [[], [1, 2]], None), ("second empty", [[1, 2], []], None), ("crossed", [1, 2], {"min": 5}),
        ("one", [3], None), ("zero", [0, 0], None), ("text", ["a"], None), ("text inside", [1, "a"], None), ("none", [1, None], None),
        ("tuple", (1, 2, 3), None), ("minus zero", [-0.0, 0.001, -0.001], {"height": 3}), ("halves", [0.5, 1.5, 2.5, 3.5], None),
        ("large", [1e9, 1.1e9], {"height": 5}), ("huge", [1e300, 1], {"height": 5}), ("inf", [math.inf, 1], {"height": 5}),
        ("format", [1, 2], {"format": "{}"}), ("offset 0", [1, 2], {"offset": 0}),
    ]:
        yield pair(label, series, cfg)


def benches():
    rng = random.Random(2)
    a = walk(rng, 120, False, 0)
    many = [walk(rng, 200, False, 0.02) for _ in range(4)]
    cfg = {"height": 15}
    colors = {"height": 30, "colors": [asciichartpy.red, asciichartpy.green, None]}
    yield "120 points, 15 rows high", lambda: asciichartpy.plot(a, cfg), lambda: port.plot(a, cfg)
    yield "4 series of 200 points, 30 rows, colours", lambda: asciichartpy.plot(many, colors), lambda: port.plot(many, colors)
    yield "2 points", lambda: asciichartpy.plot([1, 2]), lambda: port.plot([1, 2])
