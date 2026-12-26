import random
import warnings

import mercantile
import mor_ffi

port = mor_ffi.load("mercantile")
warnings.simplefilter("ignore")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "geo",
    "purpose": "Web map tiles, their bounds and quadkeys",
    "license": "BSD-3-Clause",
    "url": "https://github.com/mapbox/mercantile",
    "covers": "`tile`, `tiles`, `bounds`, `ul`, `xy`, `xy_bounds`, `lnglat`, `quadkey`, `quadkey_to_tile`, `parent`, "
              "`children`, `neighbors`, `bounding_tile` and `simplify`",
    "limits": "No GeoJSON functions and no command line. Zoom 0 to 30 (28 for `simplify`). Tile numbers are exact, and "
              "coordinates are equal within a relative difference of 1e-12. `simplify` gains from a better method, and "
              "`parent` is plain Python.",
}


def cases():
    rng = random.Random(1)
    nan, inf = float("nan"), float("inf")
    points = [(0, 0), (180, 85), (-180, -85), (181, 91), (0, 90), (0, -90), (0, 89.9999999), (nan, 0), (0, nan), (-200, 10),
              (inf, 0), (0, 100)]
    points += [(rng.uniform(-180, 180), rng.uniform(-88, 88)) for _ in range(100)]
    for lng, lat in points:
        z = rng.randrange(0, 31)
        for cut in (False, True):
            yield f"tile {lng} {lat} {z} {cut}", lambda: mercantile.tile(lng, lat, z, cut), lambda: port.tile(lng, lat, z, cut)
            yield f"xy {lng} {lat} {cut}", lambda: mercantile.xy(lng, lat, cut), lambda: port.xy(lng, lat, cut)
            x, y = lng * 2e5, lat * 3e5
            yield f"lnglat {x} {y} {cut}", lambda: mercantile.lnglat(x, y, cut), lambda: port.lnglat(x, y, cut)
        east, north = lng + rng.choice([0, 1e-4, 1, 40]), lat + rng.choice([0, 1e-4, 1, 20])
        for cut in (False, True):
            yield (f"bounding {lng} {lat} {east} {north} {cut}",
                   lambda: mercantile.bounding_tile(lng, lat, east, north, truncate=cut),
                   lambda: port.bounding_tile(lng, lat, east, north, truncate=cut))
        zooms = rng.choice([0, 3, [1, 4], (2,), 5])
        yield (f"tiles {lng} {lat} {east} {north} {zooms}",
               lambda: list(mercantile.tiles(lng, lat, east, north, zooms)),
               lambda: list(port.tiles(lng, lat, east, north, zooms)))
    yield "far south", lambda: mercantile.lnglat(0, -1e10), lambda: port.lnglat(0, -1e10)
    yield "two numbers", lambda: mercantile.bounding_tile(5, 6), lambda: port.bounding_tile(5, 6)
    yield ("over the date line", lambda: list(mercantile.tiles(170, -20, -170, 20, [4, 5])),
           lambda: list(port.tiles(170, -20, -170, 20, [4, 5])))
    tiles = [(0, 0, 0), (1, 1, 1), (486, 332, 10), (-1, 0, 2), (4, 4, 2), (9, 9, 1), (0, 0, -1), (0, 0, 1.5), (0.5, 0, 1), (1, 2),
             (0, 0, 31)]
    for _ in range(80):
        z = rng.randrange(1, 31)
        tiles.append((rng.randrange(2 ** z), rng.randrange(2 ** z), z))
    for t in tiles:
        for f in ("ul", "bounds", "xy_bounds", "quadkey", "neighbors", "parent", "children"):
            yield f"{f} {t}", lambda: getattr(mercantile, f)(t), lambda: getattr(port, f)(t)
            yield f"{f} {t} apart", lambda: getattr(mercantile, f)(*t), lambda: getattr(port, f)(*t)
        for step in (-3, 0, 1, 2, 3):
            zoom = t[-1] + step
            for f in ("parent", "children"):
                yield (f"{f} {t} zoom {zoom}", lambda: getattr(mercantile, f)(t, zoom=zoom),
                       lambda: getattr(port, f)(t, zoom=zoom))
    for key in ["", "0", "0313102310", "4", "01a", "é", "3" * 30, "0" * 31] + \
            ["".join(rng.choice("0123") for _ in range(rng.randrange(1, 31))) for _ in range(40)]:
        yield f"quadkey {key!r}", lambda: mercantile.quadkey_to_tile(key), lambda: port.quadkey_to_tile(key)
    for i in range(40):
        z = rng.randrange(1, 7)
        some = [(rng.randrange(2 ** z), rng.randrange(2 ** z), z) for _ in range(rng.randrange(0, 60))]
        some += [c for t in some[:9] for c in mercantile.children(t, zoom=t[2] + rng.randrange(3))]
        some = [mercantile.Tile(*t) for t in some]
        rng.shuffle(some)
        yield f"simplify {i} {len(some)}", lambda: set(mercantile.simplify(some)), lambda: port.simplify(some)


def benches():
    rng = random.Random(2)
    points = [(rng.uniform(-180, 180), rng.uniform(-85, 85)) for _ in range(500)]
    tiles = [mercantile.tile(*p, 14) for p in points]
    many = list(mercantile.tiles(5, 45, 11, 49, 11))
    yield ("Tile for each of 500 places", lambda: [mercantile.tile(*p, 14) for p in points],
           lambda: [port.tile(*p, 14) for p in points])
    yield "Bounds of 500 tiles", lambda: [mercantile.bounds(t) for t in tiles], lambda: [port.bounds(t) for t in tiles]
    yield (f"All {len(many):,} tiles in a box", lambda: list(mercantile.tiles(5, 45, 11, 49, 11)),
           lambda: list(port.tiles(5, 45, 11, 49, 11)))
    yield f"Simplify {len(many):,} tiles", lambda: set(mercantile.simplify(many)), lambda: port.simplify(many)
