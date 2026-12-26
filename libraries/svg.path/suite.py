import random

import mor_ffi
from svg import path as original

port = mor_ffi.load("svg.path")
# Relative, or absolute below 1. Lengths are sums of thousands of small steps, and sines differ in the last digit.
TOLERANCE = 1e-9

LIBRARY = {
    "topic": "graphics",
    "purpose": "Reading, writing and measuring the paths of SVG images",
    "license": "MIT",
    "url": "https://github.com/regebro/svg.path",
    "covers": "`parse_path`, `Path` with `d`, `length`, `lengths`, `point`, `tangent`, `boundingbox` and the list operations, and the "
              "segments `Move`, `Line`, `Close`, `CubicBezier`, `QuadraticBezier` and `Arc` with their own `point`, `tangent`, "
              "`length` and `boundingbox`",
    "limits": "A segment cannot be changed after it was made, and its coordinates are stored as complex numbers. No `set_smooth_from`, no "
              "center and angles of an `Arc`, and no coordinates above 1e50. A length is refused if it needs more than 4 million steps, "
              "which happens with an `error` that is too small. Numbers are equal within 1e-9.",
}

ICONS = [
    "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z",
    "M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z",
    "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a.996.996 0 0 0 0-1.41l-2.34-2.34a.996.996 0 0 0-1.41 0l-1.83 "
    "1.83 3.75 3.75 1.83-1.83z",
    "M21 3H3c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 16H3V5h18v14z",
]


def split(z):
    return (z.real, z.imag)


def plain(segments):
    out = []
    for s in segments:
        out.append((type(s).__name__, s.start, s.end, s.relative))
        for name in ("control1", "control2", "control", "radius", "rotation", "arc", "sweep", "smooth"):
            if hasattr(s, name):
                out.append(getattr(s, name))
    return out


def number(rng):
    x = rng.choice([rng.randrange(-300, 300), round(rng.uniform(-200, 200), 2), round(rng.uniform(-1, 1), 3), rng.uniform(-50, 50)])
    s = str(x)
    return s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) and rng.random() < 0.5 else s


def path_text(rng, n):
    out = "Mm"[rng.randrange(2)] + f"{number(rng)} {number(rng)}"
    for _ in range(n):
        c = rng.choice("LlHhVvCcSsQqTtAaZzMm")
        count = {"H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "A": 7, "Z": 0}.get(c.upper(), 2)
        groups = rng.choice([1, 1, 1, 2]) if count else 1
        out += rng.choice(["", " "]) + c
        for _ in range(groups):
            if count == 7:
                rx = rng.randrange(1, 90)
                values = [rx, rng.choice([rx, rng.randrange(1, 60)]), rng.choice([0, 0, 30, -45, 90]), rng.randrange(2), rng.randrange(2),
                          number(rng), number(rng)]
            else:
                values = [number(rng) for _ in range(count)]
            out += rng.choice([" ", ","]).join(map(str, values)) + rng.choice([" ", "\n", ", "])
    return out


def cases():
    rng = random.Random(1)
    texts = ["", " ", "M", "M1", "M 1 2", "m1,2,3,4", "M,1 2", "M1 2 3", "M1 2 3 x", "M1 2 L x", "M1 2 L 3", "M1 2 L 3 4 5 x L 9 9", "L1 2", "z",
             "L1 2z", "M1 2z", "M1 2z3", "M1 2zz", "M1 2 x", "x M1 2", "MM1 2", "M1 2L", "M1e2-3e-1", "M1e 2", "M1.5.5", "M.5.5-.5-.5", "M- 1", "M. 1",
             "M+1+2", "M1 2h3 4 5v-1-2", "M0 0A5 5 0 0110 0", "M0 0a5 5 0 1 0 10 0 5 5 0 01 3 3", "M0 0A-5 5 0 0 1 10 0",
             "M0 0A5 -5 0 0 1 10 0", "M0 0A5 5 0 2 1 10 0", "M0 0A5 5 0 0", "M0 0A0 5 0 0 1 10 0", "M0 0A5 5 0 0 1 0 0", "M0 0A1 1 0 0 1 10 0",
             "M0 0A50 20 30 1 1 10 5", "M0 0T1 1 2 3", "M0 0S1 1 2 3", "M0 0C1 1 2 2 3 3S4 4 5 5", "M0 0C0 0 0 0 0 0", "M0 0Q0 0 0 0",
             "M0 0Q5 0 10 0", "M0 0Q10 0 5 0", "M1000000 1234567 1000.125 1000.375 .00001234565 -0 99999.95 999999.5", "é", "M1 2é", "M1 2 é",
             "M1\u00a02", "M1 2\u00a0", "M1\v2", "M1 2\v", "M1e999 2", "M1e30 2 3 4", "M0 0l1 0\x1f", "M1 2 3 é L é", "M0 0 0 1 A"] + ICONS
    texts += [path_text(rng, rng.randrange(1, 9)) for _ in range(150)]
    texts += ["M0 0" + "".join(rng.choice("MLCQAZz 0123.-,e") for _ in range(rng.randrange(1, 14))) for _ in range(150)]
    for t in texts:
        yield f"parse {t[:50]!r}", lambda: plain(original.parse_path(t)), lambda: plain(port.parse_path(t))
        yield f"write {t[:50]!r}", lambda: original.parse_path(t).d(), lambda: port.parse_path(t).d()
        yield f"repr {t[:50]!r}", lambda: repr(original.parse_path(t)), lambda: repr(port.parse_path(t))
        try:
            a, b = original.parse_path(t), port.parse_path(t)
            if any(abs(z) > 1e5 for s in a for z in (s.start, s.end)):
                continue  # the original needs hours for the length of curves with such numbers
        except (ValueError, AssertionError, IndexError, mor_ffi.Unsupported):
            continue
        yield f"length {t[:50]!r}", lambda: a.length(1e-6), lambda: b.length(1e-6)
        yield f"lengths {t[:50]!r}", lambda: a.lengths, lambda: b.lengths
        yield f"box {t[:50]!r}", lambda: a.boundingbox(), lambda: b.boundingbox()
        for pos in (0, 1, rng.random(), rng.random(), 1.5, -0.1):
            yield f"point {pos} {t[:50]!r}", lambda: split(a.point(pos, 1e-6)), lambda: split(b.point(pos, 1e-6))
            yield f"tangent {pos} {t[:50]!r}", lambda: split(a.tangent(pos, 1e-6)), lambda: split(b.tangent(pos, 1e-6))
        for i in range(min(len(a), 4)):
            pos = rng.choice([0, 1, rng.random(), 1.2])
            yield f"segment {i} {t[:50]!r}", lambda: [split(a[i].point(pos)), a[i].length(1e-5, 3)], \
                lambda: [split(b[i].point(pos)), b[i].length(1e-5, 3)]
            yield f"segment box {i} {t[:50]!r}", lambda: [a[i].boundingbox(), split(a[i].tangent(pos))], \
                lambda: [b[i].boundingbox(), split(b[i].tangent(pos))]
        i, j = rng.randrange(-3, 4), rng.randrange(-3, 4)

        def edit(module, p):
            q = module.Path(*p)
            same = q == p
            q.insert(i, module.Line(1 + 2j, 3 + 0j))
            q.append(module.Close(3 + 0j, 0j))
            q[0] = module.Move(1j)
            del q[j]
            return [plain(q), len(q), same, q == p, plain(q[1:3]), q.length(1e-5)]
        yield f"edit {i} {j} {t[:50]!r}", lambda: edit(original, a), lambda: edit(port, b)
    for name, args in (("Line", (0, 1)), ("Arc", (0, 5 + 3j, 10, 1, 0, 4j)), ("CubicBezier", (0, 1j, 2, 3)), ("QuadraticBezier", (0, 1j, 2))):
        yield f"make {name}", lambda: plain([getattr(original, name)(*map(complex, args))]) if name != "Arc" \
            else original.Path(getattr(original, name)(*args)).d(), \
            lambda: plain([getattr(port, name)(*args)]) if name != "Arc" else port.Path(getattr(port, name)(*args)).d()


def benches():
    rng = random.Random(2)
    icons = ICONS * 5
    drawing = "M0 0" + "".join(f"c{rng.randrange(-9, 9)} {rng.random():.2f} {rng.random():.2f}-{rng.random():.2f} 3 {rng.randrange(-9, 9)}"
                               for _ in range(500))
    curve = "M100,200 C100,100 250,100 250,200 S400,300 400,200 A30 50 0 0 1 162.55 162.45"
    a, b = [original.parse_path(t) for t in icons], [port.parse_path(t) for t in icons]
    c, d = original.parse_path(curve), port.parse_path(curve)
    c.length(1e-5), d.length(1e-5)
    places = [i / 100 for i in range(101)]
    yield ("Read 20 icons", lambda: [plain(original.parse_path(t)) for t in icons], lambda: [plain(port.parse_path(t)) for t in icons])
    yield ("Read and write a path of 500 curves", lambda: original.parse_path(drawing).d(), lambda: port.parse_path(drawing).d())
    yield ("Bounding boxes of 20 icons", lambda: [p.boundingbox() for p in a], lambda: [p.boundingbox() for p in b])
    yield ("Length of a path with 3 curves", lambda: original.parse_path(curve).length(1e-5), lambda: port.parse_path(curve).length(1e-5))
    yield ("101 points on a path that was measured before", lambda: [split(c.point(t)) for t in places],
           lambda: [split(d.point(t)) for t in places])
