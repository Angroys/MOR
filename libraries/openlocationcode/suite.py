import random

from openlocationcode import openlocationcode as olc
import mor_ffi

port = mor_ffi.load("openlocationcode")

LIBRARY = {
    "topic": "geo",
    "purpose": "Google's plus codes for places",
    "license": "Apache-2.0",
    "url": "https://github.com/google/open-location-code",
    "covers": "All functions: `encode`, `decode`, `isValid`, `isShort`, `isFull`, `shorten` and `recoverNearest`",
    "limits": "A longitude beyond a million degrees is refused. The original loops for a very long time there.",
}


def cases():
    rng = random.Random(1)
    points = [(0, 0), (90, 180), (-90, -180), (90, 1), (91, 181), (-91, -181), (100, 540), (float("nan"), 0),
              (0, float("nan")), (1, 1e9), (47.0000625, 8.0000625), (20.3701135, 2.78223535156)]
    points += [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(120)]
    points += [(rng.randrange(-720000, 720000) / 8000, rng.randrange(-1440000, 1440000) / 8000) for _ in range(120)]
    points += [(rng.uniform(89.9, 90.1), rng.uniform(-400, 400)) for _ in range(20)]
    codes = ["", "+", "2", "8FWC2345+G6", "8fwc2345+g6g", "8FWCX400+", "8FWC2345+G", "8FWC2_45+G6", "8FWC2η45+G6",
             "8FWC2345+G6+", "8FWC2300+G6", "WC2300+G6g", "WC2345+G", "WC2345+G6g", "2345+G6", "45+G6", "+G6", "22+",
             "X2222222+22", "CX222222+22", "CW222222+22", "C2X22222+22", "00000000+", "80000000+", "8F000000+", "+22222222",
             "8FWC2345G6", "8FWC2345+G6789CFG", "8FWC2345+G6789CFGHJ", "8FWC23+45", "8FWC0300+", "\ud800+22", "8F0C0000+"]
    for lat, lng in points:
        for n in (10, rng.randrange(2, 17), rng.choice([1, 0, -4, 3, 9, 20])):
            yield f"encode {lat} {lng} {n}", lambda: olc.encode(lat, lng, n), lambda: port.encode(lat, lng, n)
            try:
                codes.append(olc.encode(lat, lng, n))
            except (ValueError, TypeError):
                pass
    for code in codes:
        for f in ("isValid", "isShort", "isFull"):
            yield f"{f} {code!r}", lambda: getattr(olc, f)(code), lambda: getattr(port, f)(code)
        yield (f"decode {code!r}", lambda: list(vars(olc.decode(code)).values()) and str(olc.decode(code)),
               lambda: str(port.decode(code)))
        lat, lng = rng.choice(points[12:])
        try:
            area = olc.decode(code)
            lat, lng = (c + rng.choice([0, 0.0004, 0.01, 0.2, 5]) for c in area.latlng())
        except ValueError:
            pass
        yield (f"shorten {code!r} {lat} {lng}", lambda: olc.shorten(code, lat, lng),
               lambda: port.shorten(code, lat, lng))
        for part in (code, code[4:], code[6:], code[8:]):
            yield (f"recover {part!r} {lat} {lng}", lambda: olc.recoverNearest(part, lat, lng),
                   lambda: port.recoverNearest(part, lat, lng))


def benches():
    rng = random.Random(2)
    points = [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(500)]
    codes = [olc.encode(*p) for p in points]
    yield ("Encode 500 places", lambda: [olc.encode(*p) for p in points], lambda: [port.encode(*p) for p in points])
    yield ("Decode 500 codes", lambda: [olc.decode(c).latlng() for c in codes],
           lambda: [port.decode(c).latlng() for c in codes])
    yield ("Shorten 500 codes", lambda: [olc.shorten(c, *p) for c, p in zip(codes, points)],
           lambda: [port.shorten(c, *p) for c, p in zip(codes, points)])
