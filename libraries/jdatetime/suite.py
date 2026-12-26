import datetime
import random

import jdatetime
import mor_ffi

port = mor_ffi.load("jdatetime")

LIBRARY = {
    "topic": "dates",
    "purpose": "Jalali (Persian) calendar dates",
    "license": "PSF-2.0, with the conversion under LGPL-2.1-or-later",
    "url": "https://github.com/slashmili/python-jalali",
    "covers": "The `date` class: conversion to and from Gregorian dates, day numbers, weeks, comparing, adding days and "
              "`strftime`",
    "limits": "No `datetime` class, no `strptime` and no Persian month and day names.",
}


def plain(x):
    return (x.year, x.month, x.day) if hasattr(x, "togregorian") else x


def cases():
    rng = random.Random(1)
    day = datetime.timedelta
    greg = [datetime.date(622, 3, 22), datetime.date(622, 3, 21), datetime.date(1, 1, 1), datetime.date(9999, 12, 31),
            datetime.date(2024, 2, 29), datetime.datetime(2020, 3, 20, 5)]
    greg += [datetime.date.fromordinal(rng.randrange(227000, 3650000)) for _ in range(120)]
    greg += [datetime.date(y, 3, d) for y in range(1995, 2030) for d in (19, 20, 21, 22)]
    for g in greg:
        yield (f"from {g}", lambda: plain(jdatetime.date.fromgregorian(date=g)), lambda: plain(port.date.fromgregorian(date=g)))
    for y, m, d in [(2000, 13, 1), (2000, 14, 1), (2000, 0, 5), (2000, 2, 31), (2000, 1, 400), (100, 1, 1), (2000.5, 1, 1)]:
        yield (f"from {y} {m} {d}", lambda: plain(jdatetime.date.fromgregorian(year=y, month=m, day=d)),
               lambda: plain(port.date.fromgregorian(year=y, month=m, day=d)))
    yield "from nothing", lambda: jdatetime.date.fromgregorian(), lambda: port.date.fromgregorian()
    yield "from text", lambda: jdatetime.date.fromgregorian(date="x"), lambda: port.date.fromgregorian(date="x")
    for args in [(1400, 12, 30), (1399, 12, 30), (0, 1, 1), (9378, 1, 1), (1400, 13, 1), (1400, 7, 31), (1400, 1, 0), ("1", 1, 1)]:
        yield f"date {args}", lambda: plain(jdatetime.date(*args)), lambda: plain(port.date(*args))
    for text in ["1400-02-03", "14000203", "1400-2-3", "", "1400-13-01", "1400-02-03x", 5]:
        yield (f"iso {text}", lambda: plain(jdatetime.date.fromisoformat(text)),
               lambda: plain(port.date.fromisoformat(text)))
    for n in [0, 1, 2, 500000, 3425165, 3425166, 99999999] + [rng.randrange(1, 3425000) for _ in range(40)]:
        yield (f"day {n}", lambda: plain(jdatetime.date.fromordinal(n)), lambda: plain(port.date.fromordinal(n)))
    formats = ["%Y-%m-%d", "%A %a %B %b", "%c", "%x|%X", "%j %w %W %y", "%-d/%-m %-H %-M %-S %-I", "%H%M%S%f%p%I%z%Z", "%%Y %q %-Y %",
               "%-", "%--d", "%-%", "%é ü", "", "%Q%", "\ud800%d"]
    dates = [(1, 1, 1), (9377, 12, 29), (1403, 12, 30)]
    dates += [(rng.randrange(1, 9377), rng.randrange(1, 13), rng.randrange(1, 30)) for _ in range(60)]
    for t in dates:
        a, b = jdatetime.date(*t), port.date(*t)
        for f in ("togregorian", "toordinal", "isleap", "yday", "weekday", "isoweekday", "weeknumber", "isocalendar",
                  "isoformat", "ctime", "__repr__", "__str__", "__hash__"):
            yield f"{f} {t}", lambda: getattr(a, f)(), lambda: getattr(b, f)()
        for f in formats:
            yield f"{f!r} {t}", lambda: a.strftime(f), lambda: b.strftime(f)
        n = rng.choice([1, -1, 30, 400, -400, 10 ** 6, -10 ** 6, 4 * 10 ** 6])
        yield f"{t} + {n}", lambda: plain(a + day(n)), lambda: plain(b + day(n))
        yield f"{t} - {n}", lambda: plain(a - day(n, 5)), lambda: plain(b - day(n, 5))
        o = rng.choice(dates)
        c, e = jdatetime.date(*o), port.date(*o)
        yield f"{t} and {o}", lambda: [a - c, a < c, a <= c, a > c, a >= c, a == c], \
            lambda: [b - e, b < e, b <= e, b > e, b >= e, b == e]
        g = datetime.date(2000, 1, 1)
        yield f"{t} and Gregorian", lambda: [a - g, a < g, a >= g, a == g], lambda: [b - g, b < g, b >= g, b == g]
        yield f"replace {t}", lambda: plain(a.replace(month=12, day=30)), lambda: plain(b.replace(month=12, day=30))
        yield f"{t} + number", lambda: a + 5, lambda: b + 5


def benches():
    rng = random.Random(2)
    greg = [datetime.date.fromordinal(rng.randrange(690000, 750000)) for _ in range(500)]
    a = [jdatetime.date.fromgregorian(date=g) for g in greg]
    b = [port.date.fromgregorian(date=g) for g in greg]
    yield ("500 dates from Gregorian", lambda: [plain(jdatetime.date.fromgregorian(date=g)) for g in greg],
           lambda: [plain(port.date.fromgregorian(date=g)) for g in greg])
    yield "500 dates to Gregorian", lambda: [d.togregorian() for d in a], lambda: [d.togregorian() for d in b]
    yield ("Write 500 dates as text", lambda: [d.strftime("%A %d %B %Y") for d in a],
           lambda: [d.strftime("%A %d %B %Y") for d in b])
