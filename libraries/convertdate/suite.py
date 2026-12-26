import random
import warnings

import convertdate
import mor_ffi

port = mor_ffi.load("convertdate")
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "dates",
    "purpose": "Dates in the Hebrew, Islamic, Julian, Indian, Coptic and other calendars",
    "license": "MIT",
    "url": "https://github.com/fitnr/convertdate",
    "covers": "`to_jd`, `from_jd`, `to_gregorian` and `from_gregorian` for `gregorian`, `julian`, `hebrew`, `islamic`, "
              "`indian_civil`, `coptic` and `iso`, and `to_jd` and `from_jd` for `ordinal`",
    "limits": "No Persian, Mayan, Bahai, French, Armenian or positivist calendar, no holidays, month lists or text. Whole "
              "numbers below a million. A large part of the Hebrew gain comes from the original's deprecation warnings, "
              "which it raises inside its own loops.",
}

NAMES = ["gregorian", "julian", "hebrew", "islamic", "indian_civil", "coptic", "iso", "ordinal"]


def cases():
    rng = random.Random(1)
    days = [0, 0.5, 2446896.5, 2299160.5, 2299161.5, 1721425.5, 347995.5, -1000.5, 2451545.0, 2451544.75, float("nan"),
            float("inf")]
    days += [rng.randrange(300000, 3500000) + 0.5 for _ in range(150)]
    days += [rng.uniform(1.8e6, 3e6) for _ in range(60)] + [rng.randrange(-200000, 300000) + 0.5 for _ in range(30)]
    dates = [(2000, 2, 29), (1900, 2, 29), (1, 1, 1), (0, 1, 1), (-1, 12, 31), (2000, 13, 1), (2000, 14, 1), (2000, 16, 1),
             (2000, 0, 5), (2000, 4, 31), (2000, 1, 0), (2000, -3, 5), (5747, 13, 29), (5700, 6, 29), (2000.5, 1, 1), (10 ** 7, 1, 1)]
    dates += [(rng.randrange(-500, 7000), rng.randrange(1, 14), rng.randrange(1, 32)) for _ in range(150)]
    for name in NAMES:
        a, b = getattr(convertdate, name), getattr(port, name)
        for jd in days:
            yield f"{name} from {jd}", lambda: tuple(a.from_jd(jd)), lambda: b.from_jd(jd)
        for d in dates:
            if name == "ordinal":
                yield f"{name} {d}", lambda: a.to_jd(d[0], d[2]), lambda: b.to_jd(d[0], d[2])
                continue
            yield f"{name} to jd {d}", lambda: a.to_jd(*d), lambda: b.to_jd(*d)
            if name != "gregorian":
                yield f"{name} to gregorian {d}", lambda: a.to_gregorian(*d), lambda: b.to_gregorian(*d)
                yield f"{name} from gregorian {d}", lambda: tuple(a.from_gregorian(*d)), lambda: b.from_gregorian(*d)


def benches():
    rng = random.Random(2)
    dates = [(rng.randrange(1600, 2200), rng.randrange(1, 13), rng.randrange(1, 29)) for _ in range(200)]
    for name, title in (("islamic", "Islamic"), ("hebrew", "Hebrew"), ("julian", "Julian")):
        a, b = getattr(convertdate, name), getattr(port, name)
        yield (f"200 dates to the {title} calendar", lambda a=a: [a.from_gregorian(*d) for d in dates],
               lambda b=b: [b.from_gregorian(*d) for d in dates])
    yield ("200 dates to Julian days", lambda: [convertdate.gregorian.to_jd(*d) for d in dates],
           lambda: [port.gregorian.to_jd(*d) for d in dates])
