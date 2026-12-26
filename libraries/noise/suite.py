import random

import noise

import mor_ffi

port = mor_ffi.load("noise")

LIBRARY = {
    "topic": "graphics",
    "purpose": "Perlin and simplex noise",
    "license": "MIT",
    "url": "https://github.com/caseman/noise",
    "covers": "`pnoise1`, `pnoise2`, `pnoise3`, `snoise2`, `snoise3` and `snoise4` with all their options",
    "limits": "**Slower for single points.** The original is written in C, and a call from Python into Blood costs more "
              "than a call into a C extension. `snoise2_grid` computes a whole grid in one call, which the original does "
              "not have. Refuses input for which the C code reads outside its table or overflows, such as coordinates "
              "of 1e9 or more or a `repeat` of 0. `snoise4` differs on purpose when it gets a `lacunarity`: noise 1.2.2 then writes to a "
              "random address and can crash, and the port follows the corrected code on GitHub. That case is not compared. "
              "The shader helpers are not included. "
              "**On Macs with Apple silicon** the original rounds differently, because its C code is compiled with fused "
              "multiply-add there. Its results then differ from the port's, usually in the last digits but by up to 0.2 in "
              "extreme cases. The port gives the same values on every computer. `run.py test noise` passes there only with "
              "the original built by `CFLAGS=\"-O3 -ffp-contract=off\" pip install --no-binary noise noise==1.2.2`.",
    "compiled": True,
}


def pair(name, *args, **kw):
    return (f"{name}{args} {kw}", lambda: getattr(noise, name)(*args, **kw), lambda: getattr(port, name)(*args, **kw))


def cases():
    rng = random.Random(1)
    for i in range(1500):
        size = rng.choice([1, 9, 300, 5000])
        p = [rng.uniform(-size, size) if i % 7 else rng.randrange(-9, 9) / 2 for _ in range(4)]
        kw = {} if i % 3 == 0 else dict(octaves=rng.randrange(1, 9), persistence=rng.uniform(0.1, 1.5),
                                       lacunarity=rng.choice([2.0, 1.7, 3]))
        yield pair("snoise3", *p[:3], **kw)
        # noise 1.2.2 writes to a random address when snoise4 gets a lacunarity, so it cannot be compared with one.
        yield pair("snoise4", *p, **{k: v for k, v in kw.items() if k != "lacunarity"})
        yield pair("snoise2", *p[:2], **kw)
        yield pair("snoise2", *p[:2], base=rng.uniform(-9, 9), **kw)
        rx, ry, rz = (rng.randrange(1, 2000) for _ in range(3))
        yield pair("snoise2", *p[:2], repeatx=rx, repeaty=ry + 0.5, base=2.5, **kw)
        yield pair("snoise2", *p[:2], repeatx=rx, **kw)
        yield pair("snoise2", *p[:2], repeaty=ry, **kw)
        base = rng.choice([0, 0, 1])
        yield pair("pnoise1", p[0], repeat=rx, base=base, **kw)
        yield pair("pnoise2", *p[:2], repeatx=rx + 0.25, repeaty=ry, base=base, **kw)
        yield pair("pnoise3", *p[:3], repeatx=rx, repeaty=ry, repeatz=rz, base=base, **kw)
        yield pair("pnoise3", *p[:3], **kw)
    for name, n in [("snoise2", 2), ("snoise3", 3), ("snoise4", 4), ("pnoise1", 1), ("pnoise2", 2), ("pnoise3", 3)]:
        p = [0.3] * n
        yield pair(name, *p, octaves=0)
        yield pair(name, *p, octaves=-1)
        yield pair(name, *p, octaves=1.5)
        yield pair(name, *p[1:], "x")
        yield pair(name, *p[1:])
        yield pair(name, *[1] * n)
    for x in (-3.7, 0.2, 250.4):
        yield pair("pnoise1", x, base=100)
        yield pair("pnoise1", x, repeat=-7)


def benches():
    rng = random.Random(2)
    p = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(1000)]
    axis = [i / 16 for i in range(128)]
    yield ("Simplex noise in 2D for 1,000 points, one call each", lambda: [noise.snoise2(*q) for q in p],
           lambda: [port.snoise2(*q) for q in p])
    yield ("Perlin noise in 2D with 8 octaves, 1,000 points", lambda: [noise.pnoise2(*q, octaves=8) for q in p],
           lambda: [port.pnoise2(*q, octaves=8) for q in p])
    yield ("A 128 x 128 grid with 4 octaves, in one call with Blood",
           lambda: [noise.snoise2(x, y, octaves=4) for y in axis for x in axis],
           lambda: port.snoise2_grid(axis, axis, octaves=4).tolist())
