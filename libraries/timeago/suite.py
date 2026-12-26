import datetime
import random

import mor_ffi
import timeago

port = mor_ffi.load("timeago")

LIBRARY = {
    "topic": "dates",
    "purpose": "Say how long ago something was, such as \"3 minutes ago\"",
    "license": "MIT",
    "url": "https://github.com/hustcc/timeago",
    "covers": "`format` for `timedelta`, `datetime`, `date`, timestamps and texts such as `2016-05-27 21:22:20`, in all 44 "
              "languages with their plurals",
    "limits": "No times without a date, which the original takes as today. In texts, numbers must be plain digits. "
              "The error text differs.",
}

DT, TD = datetime.datetime, datetime.timedelta
LOCALES = ("bg ca da de el en en_short es eu fa_IR fi fr gl guj_IN he hu in_BG in_HI in_ID is it ja ko ml my nb_NO nl nn_NO pt_BR "
           "pt_PT ro sv_SE ta th tr vi zh_CN zh_TW ar lt pl ru sk uk").split()
SIZES = [1, 60, 3600, 86400, 7 * 86400, 365 * 86400 / 12, 365 * 86400]
TEXTS = ["2016-5-27 21:22:20", "2016-05-27 21:22:2", "2016/05/27 21:22:2", "2016-05/27 21:22:2", "2016-05-27", "2016/5/27",
         "2016-5-27-9", "2016-5-27 21:22:20:5", "2016-5", "2016-5-27 21:22", "2016-2-30", "2016-2-29", "2015-2-29", "2100-2-29",
         "2000-2-29", "2016-13-1", "2016-0-1", "2016-1-0", "0-1-1", "0001-1-1", "9999-12-31 23:59:59", "10000-1-1",
         "2016-1-1 24:00:00", "2016-1-1 23:60:00", "2016-1-1 23:59:60", "2016-1-1  12:00:00", " 2016-1-1", "2016-1-1 ", "", " ", "x",
         "2016-a-1", "2016--1-1", "-2016-1-1", "2016-1-1 a:b:c", "2016-1-1T12:00:00", "2016.1.1", "20160101", "2016-1-1 -5:00:00",
         "2016-1-1 5::3", "99999999999999999999999-1-1", "2016-1-1 5:5:5 5", "2016-01-01\u00e9", "2016-+1-1", "2016-1_0-1"]


def cases():
    rng = random.Random(1)
    edges = [0, 1, 9, 10, 11, 59, 60, 61, 119, 120, 3599, 3600, 7199, 7200, 86399, 86400, 172800, 604799, 604800, 2628000, 2627999,
             2 * 2628000, 31535999, 31536000, 63072000]
    for locale in LOCALES + ["xx", "EN", "", "en.x", "create_tests", None, 5]:
        def all_of(m):
            return [m.format(TD(seconds=s * k), None, locale) for s in edges for k in (1, -1)]
        yield f"edges {locale}", lambda: all_of(timeago), lambda: all_of(port)
        deltas = [TD(seconds=rng.choice((1, -1)) * rng.uniform(0, 130) * rng.choice(SIZES)) for _ in range(200)]
        yield (f"random {locale}", lambda: [timeago.format(d, locale=locale) for d in deltas],
               lambda: [port.format(d, locale=locale) for d in deltas])
        for n in range(0, 26):
            row = [TD(seconds=k * (n + 0.5) * s) for s in SIZES for k in (1, -1)]
            yield (f"{n} of each {locale}", lambda: [timeago.format(d, locale=locale) for d in row],
                   lambda: [port.format(d, locale=locale) for d in row])
    for d in [TD.max, TD.min, TD(microseconds=1), TD(microseconds=-1), TD(seconds=-1), TD(seconds=-0.5), TD(seconds=59.999999),
              TD(days=300000000, microseconds=999999), TD(days=-300000001, microseconds=1), TD(days=200000, microseconds=999999)]:
        yield f"{d!r}", lambda: timeago.format(d), lambda: port.format(d)
    base = DT(2016, 5, 27, 21, 22, 20)
    zone = datetime.timezone(TD(hours=3))
    values = TEXTS + [base, base.date(), base.replace(microsecond=999999), base.replace(tzinfo=zone), DT.min, DT.max, 0, 1464384122,
                      1464384122.75, -5, True, float("nan"), 1e30, [2016], b"2016-5-27", TD(5)]
    for v in values:
        for other in (base, "2016-05-28", 1464000000, base.replace(tzinfo=zone)):
            yield f"{v!r} seen from {other!r}", lambda: timeago.format(v, other), lambda: port.format(v, other)
            yield f"{other!r} seen from {v!r}", lambda: timeago.format(other, v), lambda: port.format(other, v)
    for _ in range(500):
        a = DT(1900, 1, 1) + TD(seconds=rng.randrange(200 * 365 * 86400))
        b = a + TD(seconds=rng.choice((1, -1)) * rng.uniform(0, 100) * rng.choice(SIZES))
        style = rng.choice(["%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d"])
        s, t, locale = a.strftime(style), b.strftime(style), rng.choice(LOCALES)
        yield f"{s!r} {t!r} {locale}", lambda: timeago.format(s, t, locale), lambda: port.format(s, t, locale)
        yield f"{a!r} {b!r} {locale}", lambda: timeago.format(a, b, locale), lambda: port.format(a, b, locale)


def benches():
    rng = random.Random(2)
    now = DT(2024, 6, 1, 12)
    times = [now - TD(seconds=int(rng.uniform(1, 60) * rng.choice(SIZES))) for _ in range(500)]
    texts = [str(t) for t in times]
    text = str(now)
    yield "500 times in English", lambda: [timeago.format(t, now) for t in times], lambda: [port.format(t, now) for t in times]
    yield "500 times as text", lambda: [timeago.format(t, text) for t in texts], lambda: [port.format(t, text) for t in texts]
    yield ("500 times in Polish", lambda: [timeago.format(t, now, "pl") for t in times],
           lambda: [port.format(t, now, "pl") for t in times])
