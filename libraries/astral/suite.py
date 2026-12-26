import datetime
import random

import astral
import astral.sun
import mor_ffi

port = mor_ffi.load("astral")
# Relative. For a time of day this is less than 10 microseconds, for an angle less than 2e-8 degrees.
TOLERANCE = 1e-10

LIBRARY = {
    "topic": "dates",
    "purpose": "Sunrise, sunset, twilight and the position of the sun",
    "license": "Apache-2.0",
    "url": "https://github.com/sffjunkie/astral",
    "covers": "`Observer` and, from `astral.sun`, `sun`, `dawn`, `sunrise`, `noon`, `midnight`, `sunset`, `dusk`, `daylight`, "
              "`night`, `twilight`, `golden_hour`, `blue_hour`, `time_at_elevation`, `zenith`, `azimuth` and `elevation`",
    "limits": "No moon, no city list, no `LocationInfo` and no `rahukaalam`. An `Observer` cannot be changed. Times are equal "
              "within 10 microseconds and angles within a relative 1e-10.",
}


def plain(x):
    if isinstance(x, dict):
        return [plain(v) for v in x.values()]
    if isinstance(x, tuple):
        return [plain(v) for v in x]
    if isinstance(x, datetime.datetime):
        return [x.toordinal(), x.hour * 3600 + x.minute * 60 + x.second + x.microsecond / 1e6, str(x.utcoffset())]
    return x


def cases():
    rng = random.Random(1)
    zones = ["UTC", "Europe/London", "America/New_York", "Asia/Kolkata", "Pacific/Auckland", datetime.timezone.utc,
             datetime.timezone(datetime.timedelta(hours=-9))]
    places = [(51.4733, -0.0008333), (90, 0), (-90, 10), (0, 0), (0, 180), (10, -180), (69.6, 18.9), (78.2, 15.6), (-33.9, 151.2),
              (64.1, -21.9, 100.0), (40.7, -74.0, (100.0, 500.0)), (40.7, -74.0, (-50.0, 500.0)), (40.7, -74.0, (0.0, 5.0)),
              (40.7, -74.0, -20.0), ("51°28'24\"N", "0°0'3\"W"), ("x", 1), (100, 500), (1, None)]
    places += [(rng.uniform(-66, 66), rng.uniform(-180, 180), rng.choice([0.0, 0.0, rng.uniform(0, 4000)])) for _ in range(60)]
    simple = ["sun", "dawn", "dusk", "sunrise", "sunset", "noon", "midnight", "daylight", "night"]
    both = ["twilight", "golden_hour", "blue_hour"]
    for p in places:
        yield f"observer {p}", lambda: repr(astral.Observer(*p)), lambda: repr(port.Observer(*p))
        try:
            a = astral.Observer(*p)
        except ValueError:
            continue
        b = port.Observer(*p)
        for _ in range(3):
            day = datetime.date(1950, 1, 1) + datetime.timedelta(days=rng.randrange(40000))
            t = datetime.datetime(day.year, day.month, day.day, rng.randrange(24), rng.randrange(60), rng.randrange(60))
            if rng.random() < 0.5:
                t = t.replace(tzinfo=datetime.timezone(datetime.timedelta(minutes=rng.choice([0, 60, -330, 720]))))
            z = rng.choice(zones)
            for f in simple:
                d = t if rng.random() < 0.1 and f not in ("sun", "daylight", "night", "midnight") else day
                yield f"{f} {p} {d} {z}", lambda: plain(getattr(astral.sun, f)(a, d, tzinfo=z)), \
                    lambda: plain(getattr(port, f)(b, d, tzinfo=z))
            for f in both:
                n = rng.choice(["RISING", "SETTING"])
                yield f"{f} {p} {day} {n}", lambda: plain(getattr(astral.sun, f)(a, day, astral.SunDirection[n], z)), \
                    lambda: plain(getattr(port, f)(b, day, port.SunDirection[n], z))
            for f in ("zenith", "azimuth", "elevation"):
                yield f"{f} {p} {t}", lambda: getattr(astral.sun, f)(a, t), lambda: getattr(port, f)(b, t)
            yield f"true elevation {p} {t}", lambda: astral.sun.elevation(a, t, False), lambda: port.elevation(b, t, False)
            h = rng.choice([-18, -5, 0, 5.5, 30, 60, 89, 95, 150])
            yield f"at {h} {p} {day}", lambda: plain(astral.sun.time_at_elevation(a, h, day, with_refraction=h != 5.5)), \
                lambda: plain(port.time_at_elevation(b, h, day, with_refraction=h != 5.5))
            n = rng.choice(["CIVIL", "NAUTICAL", "ASTRONOMICAL"])
            yield f"{n} dawn {p} {day}", lambda: plain(astral.sun.dawn(a, day, astral.Depression[n])), \
                lambda: plain(port.dawn(b, day, port.Depression[n]))
    yield "bad zone", lambda: astral.sun.noon(astral.Observer(), datetime.date(2020, 1, 1), "No/Where"), \
        lambda: port.noon(port.Observer(), datetime.date(2020, 1, 1), "No/Where")


def benches():
    a, b = astral.Observer(47.0, 28.8), port.Observer(47.0, 28.8)
    days = [datetime.date(2024, 1, 1) + datetime.timedelta(days=i) for i in range(60)]
    times = [datetime.datetime(2024, 6, 1, i // 6, i % 6 * 10) for i in range(144)]
    yield ("Sun times of 60 days", lambda: [astral.sun.sun(a, d) for d in days], lambda: [port.sun(b, d) for d in days])
    yield ("Elevation at 144 times", lambda: [astral.sun.elevation(a, t) for t in times], lambda: [port.elevation(b, t) for t in times])
    yield "One sunrise", lambda: astral.sun.sunrise(a, days[0]), lambda: port.sunrise(b, days[0])
