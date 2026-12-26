import array
import contextlib
import io
import random

import mor_ffi
import pymorton

port = mor_ffi.load("pymorton")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Morton codes (Z-order curve) for integers and coordinates",
    "license": "MIT",
    "url": "https://github.com/trevorprater/pymorton",
    "covers": "all public functions: `interleave`, `deinterleave2`, `deinterleave3` and the two for latitude and longitude",
    "limits": "One call does so little work that crossing from Python to Blood takes most of the time. "
              "`interleave2_many` is an extra that pymorton does not have. The original also prints a usage line on errors.",
}


def quiet(f, *args):
    def call():
        with contextlib.redirect_stdout(io.StringIO()):
            return f(*args)
    return call


def cases():
    rng = random.Random(1)
    for _ in range(60):
        a = [rng.choice([rng.randrange(1024), rng.randrange(65536), rng.randrange(-10**6, 10**20)]) for _ in range(3)]
        yield f"interleave2 {a[:2]}", quiet(pymorton.interleave2, *a[:2]), quiet(port.interleave2, *a[:2])
        yield f"interleave {a}", quiet(pymorton.interleave, *a), quiet(port.interleave, *a)
        yield f"deinterleave2 {a[0]}", quiet(pymorton.deinterleave2, a[0]), quiet(port.deinterleave2, a[0])
        yield f"deinterleave3 {a[2]}", quiet(pymorton.deinterleave3, a[2]), quiet(port.deinterleave3, a[2])
    places = [(0.0, 0.0), (90.0, 180.0), (-90.0, -180.0), (90.1, 180.1), (-91.5, -200.25), (1e6, -1e6), (float("nan"), 1.0),
              (float("inf"), 0.0)]
    places += [(rng.uniform(-100, 100), rng.uniform(-400, 400)) for _ in range(60)]
    for p in places:
        yield f"latlng {p}", quiet(pymorton.interleave_latlng, *p), quiet(port.interleave_latlng, *p)
        code = pymorton.interleave_latlng(*p)
        yield f"back {p}", quiet(pymorton.deinterleave_latlng, code), quiet(port.deinterleave_latlng, code)
    for code in ["", "3", "0123" * 12, "98765", "12a", " 1", "0" * 40 + "x"]:
        yield f"code {code}", quiet(pymorton.deinterleave_latlng, code), quiet(port.deinterleave_latlng, code)
    for f, args in [("interleave2", (1,)), ("interleave2", (1.0, 2)), ("interleave3", (1, 2)), ("interleave", (1,)),
                    ("interleave", (1, 2, 3, 4)), ("deinterleave2", ("1",)), ("deinterleave3", (None,)),
                    ("interleave_latlng", (1, 2.0)), ("interleave2", (True, False))]:
        yield f"{f}{args}", quiet(getattr(pymorton, f), *args), quiet(getattr(port, f), *args)


def benches():
    rng = random.Random(2)
    points = [(rng.randrange(65536), rng.randrange(65536)) for _ in range(1000)]
    codes = [pymorton.interleave2(*p) for p in points]
    places = [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(300)]
    flat = array.array("q", [v for p in points for v in p])
    yield ("Interleave 1,000 pairs, one call each", lambda: [pymorton.interleave2(x, y) for x, y in points],
           lambda: [port.interleave2(x, y) for x, y in points])
    yield ("Split 1,000 codes, one call each", lambda: [pymorton.deinterleave2(c) for c in codes],
           lambda: [port.deinterleave2(c) for c in codes])
    yield ("Encode 300 coordinates, one call each", lambda: [pymorton.interleave_latlng(*p) for p in places],
           lambda: [port.interleave_latlng(*p) for p in places])
    yield ("Interleave 1,000 pairs with the extra batch function",
           lambda: [pymorton.interleave2(x, y) for x, y in points], lambda: port.interleave2_many(flat))
