import random

import jdcal
import mor_ffi

port = mor_ffi.load("jdcal")

LIBRARY = {
    "topic": "dates",
    "purpose": "Julian dates, as astronomers use them",
    "license": "BSD-2-Clause",
    "url": "https://github.com/phn/jdcal",
    "covers": "`gcal2jd`, `jd2gcal`, `jcal2jd`, `jd2jcal` and `is_leap`, and a new `gcal2jd_many` for lists",
    "limits": "Years, months and days below a thousand million. The work per date is tiny, so a single call gains little.",
}


def cases():
    rng = random.Random(1)
    dates = [(2000, 1, 1), (-4712, 1, 1), (1582, 10, 15), (0, 0, 0), (2000, 13, 40), (2000, -5, -7), (2000.9, 1.9, 1.9),
             ("2000", "2", "3"), ("x", 1, 1), (None, 1, 1), (-10000, 2, 30), (float("nan"), 1, 1), (10 ** 10, 1, 1)]
    dates += [(rng.randrange(-9000, 9000), rng.randrange(1, 13), rng.randrange(1, 32)) for _ in range(150)]
    for d in dates:
        for f in ("gcal2jd", "jcal2jd"):
            yield f"{f} {d}", lambda: getattr(jdcal, f)(*d), lambda: getattr(port, f)(*d)
    pairs = [(2400000.5, 51544.0), (0, 0), (2400000.5, 0.5), (-0.5, -0.5), (2451545.0, 0.0), (float("inf"), 0),
             (0, float("nan")), (2451544.5, 0.25), (-5e6, 0.3)]
    pairs += [(2400000.5, rng.uniform(-3e6, 3e6)) for _ in range(120)]
    pairs += [(rng.uniform(-3e6, 3e6), rng.uniform(-1, 1)) for _ in range(60)]
    for a, b in pairs:
        for f in ("jd2gcal", "jd2jcal"):
            yield f"{f} {a} {b}", lambda: getattr(jdcal, f)(a, b), lambda: getattr(port, f)(a, b)
    for y in (0, 4, 100, 400, 1900, 2000, 2023, -4, -100, -400, 2000.5):
        yield f"leap {y}", lambda: jdcal.is_leap(y), lambda: port.is_leap(y)
    some = dates[13:]
    yield "many", lambda: [jdcal.gcal2jd(*d)[1] for d in some], lambda: port.gcal2jd_many(some)


def benches():
    rng = random.Random(2)
    dates = [(rng.randrange(1600, 2200), rng.randrange(1, 13), rng.randrange(1, 29)) for _ in range(1000)]
    jds = [jdcal.gcal2jd(*d) for d in dates]
    yield ("1,000 dates to Julian dates, one call each", lambda: [jdcal.gcal2jd(*d) for d in dates],
           lambda: [port.gcal2jd(*d) for d in dates])
    yield ("1,000 Julian dates to dates, one call each", lambda: [jdcal.jd2gcal(*j) for j in jds],
           lambda: [port.jd2gcal(*j) for j in jds])
    yield ("1,000 dates in one call (new function)", lambda: [jdcal.gcal2jd(*d)[1] for d in dates],
           lambda: port.gcal2jd_many(dates))
