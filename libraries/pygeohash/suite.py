import logging
import random

import pygeohash
from pygeohash.neighbor import get_adjacent, get_neighbors
import mor_ffi

port = mor_ffi.load("pygeohash")
logging.getLogger("pygeohash").setLevel(logging.CRITICAL)

LIBRARY = {
    "topic": "geo",
    "purpose": "Short text codes for places (geohash)",
    "license": "MIT",
    "url": "https://github.com/wdm0006/pygeohash",
    "covers": "`encode`, `encode_strictly`, `encode_many`, `decode`, `decode_exactly`, `decode_many`, `get_adjacent` and "
              "`get_neighbors`",
    "limits": "No bounding boxes, distances, statistics or plots. The original encodes and decodes in C, and only its "
              "neighbour functions are Python.",
    "compiled": True,
}


def cases():
    rng = random.Random(1)
    points = [(0.0, 0.0), (90.0, 180.0), (-90.0, -180.0), (-90.0, 180.0), (45, 90), (0.0, -0.0), (90.1, 0.0),
              (0.0, 180.1), (float("nan"), 0.0), (0.0, float("inf")), (True, 0.0), (1e-300, -1e-300)]
    points += [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(120)]
    for lat, lon in points:
        n = rng.randrange(1, 13)
        yield f"encode {lat} {lon} {n}", lambda: pygeohash.encode(lat, lon, n), lambda: port.encode(lat, lon, n)
    for n in (0, 13, -1, True, 5.0):
        yield f"precision {n}", lambda: pygeohash.encode(1.0, 2.0, n), lambda: port.encode(1.0, 2.0, n)
    alphabet = "0123456789bcdefghjkmnpqrstuvwxyz"
    hashes = ["", "a", "u4i", "U4PRUYD", "u4pruydqqvjk0", "é", "\u212a", "\u212a12", "u4\0", "zzzz", "0000", "bp", "s0"]
    hashes += ["".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 13))) for _ in range(120)]
    for h in hashes:
        yield f"decode {h!r}", lambda: pygeohash.decode(h), lambda: port.decode(h)
        yield f"exactly {h!r}", lambda: pygeohash.decode_exactly(h), lambda: port.decode_exactly(h)
        for d in ("right", "left", "top", "bottom", "up"):
            yield f"{d} of {h!r}", lambda: get_adjacent(h, d), lambda: port.get_adjacent(h, d)
        yield f"around {h!r}", lambda: get_neighbors(h), lambda: port.get_neighbors(h)
        yield f"around {h!r} with it", lambda: get_neighbors(h, True), lambda: port.get_neighbors(h, True)
    for part in (points[12:], points[:12], []):
        lats, lons = [p[0] for p in part], [p[1] for p in part]
        yield "encode many", lambda: pygeohash.encode_many(lats, lons, 9), lambda: port.encode_many(lats, lons, 9)
    yield "uneven", lambda: pygeohash.encode_many([1.0], [], 9), lambda: port.encode_many([1.0], [], 9)
    yield "decode many", lambda: pygeohash.decode_many(hashes[13:]), lambda: port.decode_many(hashes[13:])


def benches():
    rng = random.Random(2)
    points = [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(1000)]
    lats, lons = [p[0] for p in points], [p[1] for p in points]
    hashes = [pygeohash.encode(a, b, 9) for a, b in points]
    yield ("Encode 1,000 places, one call each", lambda: [pygeohash.encode(a, b) for a, b in points],
           lambda: [port.encode(a, b) for a, b in points])
    yield ("Encode 1,000 places in one call", lambda: pygeohash.encode_many(lats, lons),
           lambda: port.encode_many(lats, lons))
    yield ("Decode 1,000 geohashes", lambda: [pygeohash.decode(h) for h in hashes],
           lambda: [port.decode(h) for h in hashes])
    yield ("Neighbours of 1,000 geohashes", lambda: [get_neighbors(h) for h in hashes],
           lambda: [port.get_neighbors(h) for h in hashes])
