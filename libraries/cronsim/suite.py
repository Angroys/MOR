import datetime
import itertools
import random

import cronsim
import mor_ffi

port = mor_ffi.load("cronsim")

LIBRARY = {
    "topic": "dates",
    "purpose": "Times of a cron expression, the way Debian's cron finds them",
    "license": "BSD-3-Clause",
    "url": "https://github.com/cuu508/cronsim",
    "covers": "`CronSim` in both directions, for 5 and 6 fields with names, lists, ranges, steps, `L`, `LW` and `#`, and "
              "`CronSimError`",
    "limits": "No time zones with daylight saving time, only naive times and fixed offsets. No `explain`, and the parsed sets of "
              "values are not attributes. The error text does not name the bad field.",
}

DT = datetime.datetime
SIZES = [(0, 59), (0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
NAMES = {4: "jan feb mar apr may jun jul aug sep oct nov DEC".split(), 5: "sun mon tue wed thu fri SAT".split()}
FIXED = ["* * * * *", "*/5 * * * *", "0 0 1 * *", "0 0 31 * *", "0 0 30,31 * *", "0 0 29 2 *", "0 0 30 2 *", "0 0 31 2,4,6 *",
         "0 0 31 2 1", "0 0 30 2 */2", "0 0 */30 2 *", "0 0 L * *", "0 0 l 2 *", "0 0 LW * *", "0 0 lw,3 * *", "0 0 L/2 * *",
         "0 0 LW/9 * *", "0 0 L,30 2 *", "0 0 1-L * *", "0 0 W * *", "0 0 15W * *", "0 0 13 * 5", "0 0 13 * *", "0 0 *,13 * 5",
         "0 0 13 * *,5", "0 0 13 * */5", "0 0 1-31 * 1", "0 0 * * 5L", "0 0 * * 0L", "0 0 * * 7L", "0 0 * * 8L", "0 0 * * L",
         "0 0 * * L5", "0 0 * * friL", "0 0 * * 5#1", "0 0 * * 5#5", "0 0 * * fri#5", "0 0 * 2 mon#5", "0 0 * * 5#6", "0 0 * * 5#0",
         "0 0 * * 5#", "0 0 * * #5", "0 0 * * 0#1,7#2", "0 0 * * 1-5#1", "0 0 * * 5#1/2", "0 0 * * 5L/2", "0 0 1 * 5L,mon#2",
         "0 0 * * mon-fri", "0 0 * * mon-5", "0 0 * * fri-mon", "0 0 * * 5-7", "0 0 * * 0-7/2", "0 0 * * mon/2", "0 0 * * sun-sat/3",
         "0 0 * jan/3 *", "0 0 * nov-feb *", "0 0 * oct-dec *", "1-1/3 * * * *", "1/3 * * * *", "59/3 * * * *", "5-40/7 * * * *",
         "*/99999999999999999999999 * * * *", "3/999999999999999999999999 * * * *", "*/0 * * * *", "*/ * * * *", "/5 * * * *",
         "*/5/5 * * * *", "*/a * * * *", "1,,2 * * * *", ",1 * * * *", "1, * * * *", ", * * * *", "a * * * *", "-1 * * * *",
         "1- * * * *", "1-2-3 * * * *", "*-5 * * * *", "** * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 0 *",
         "* * * 13 *", "* * * * 8", "* * * foo *", "* * * * jan", "", "   ", "* * * *", "* * * * * * *", "* * * * * *", "*/10 * * * * *",
         "30 * * * * *", "7,59 59 23 31 12 *", "60 * * * * *", "005 * * * *", "\u0665 * * * *", "*\t*\n*  * *", "*\u3000* * * *",
         "* * * * \u017fun", "@daily", "? * * * *", "0 0 ? * 1", "* * * * m\u00f6n", "0 0 29 2 1#5", "0 0 29 feb 0L", "0 0 31 12 0#5"]


def field(rng, i):
    lo, hi = SIZES[i]

    def value():
        return rng.choice(NAMES[i]) if i in NAMES and rng.random() < 0.3 else str(rng.randint(lo, hi))

    kind = rng.random()
    if kind < 0.35:
        return "*"
    if kind < 0.45:
        return f"*/{rng.randint(1, 20)}"
    parts = []
    for _ in range(rng.choice([1, 1, 2, 3])):
        k = rng.random()
        a, b = sorted((rng.randint(lo, hi), rng.randint(lo, hi)))
        if i == 3 and k < 0.15:
            parts.append(rng.choice(["L", "LW"]))
        elif i == 5 and k < 0.25:
            parts.append(rng.choice([f"{value()}#{rng.randint(1, 5)}", f"{rng.randint(0, 7)}L"]))
        elif k < 0.55:
            parts.append(value())
        elif k < 0.75:
            parts.append(f"{a}-{b}")
        elif k < 0.9:
            parts.append(f"{a}-{b}/{rng.randint(1, 9)}")
        elif k < 0.97:
            parts.append(f"{value()}/{rng.randint(1, 9)}")
        else:
            parts.append(f"{value()}-{value()}")
    return ",".join(parts)


def walk(m, expr, start, reverse=False, n=6):
    return [str(d) for d in itertools.islice(m.CronSim(expr, start, reverse), n)]


def cases():
    rng = random.Random(1)

    def start():
        d = DT(1950, 1, 1) + datetime.timedelta(seconds=rng.randrange(130 * 365 * 86400), microseconds=rng.choice([0, 0, 1, 999999]))
        zone = rng.choice([None] * 6 + [datetime.timezone.utc, datetime.timezone(datetime.timedelta(minutes=rng.choice([0, 60, -330])))])
        return d.replace(tzinfo=zone)

    exprs = FIXED + [" ".join(field(rng, i) for i in range(rng.choice([0, 1, 1, 1, 1]), 6)) for _ in range(1200)]
    for expr in exprs:
        for back in (False, True):
            s = start()
            yield f"{expr!r} from {s!r} back={back}", lambda: walk(cronsim, expr, s, back), lambda: walk(port, expr, s, back)
    ends = [DT(9999, 12, 31, 23, 58, 30), DT(9999, 12, 31, 23, 59, 59), DT(9990, 1, 1), DT(9960, 1, 1, tzinfo=datetime.timezone.utc),
            DT(1, 1, 1), DT(1, 1, 1, 0, 1), DT(5, 3, 3), DT(1, 1, 1, 0, 0, 0, 5)]
    for s in ends:
        for expr in ("* * * * *", "0 0 29 2 *", "0 0 1 1 *", "0 0 * 2 mon#5", "* * * * * *"):
            for back in (False, True):
                def few(m):  # up to the end of the calendar
                    return [str(d) for _, d in zip(range(2), m.CronSim(expr, s, back))]
                yield f"{expr!r} near the end {s} back={back}", lambda: few(cronsim), lambda: few(port)
    for expr in ("0 0 29 2 mon#5", "0 0 30 2 0#5,1", "0 0 29 2 1#1", "0 0 31 4 */9", "0 0 L 2 1#1", "0 0 */31 2 1"):
        def again(m):  # an iterator goes on after its end
            it = m.CronSim(expr, DT(2024, 1, 1))
            return [str(next(it, "end")) for _ in range(5)]
        yield f"after the end {expr!r}", lambda: again(cronsim), lambda: again(port)
    for expr, s in ((5, DT(2024, 1, 1)), (None, DT(2024, 1, 1)), ("* * * * *", "2024"), ("* * * * *", datetime.date(2024, 1, 1))):
        yield f"wrong types {expr!r} {s!r}", lambda: walk(cronsim, expr, s), lambda: walk(port, expr, s)


def benches():
    start = DT(2024, 1, 1)
    exprs = ["*/5 * * * *", "0 9-17 * * mon-fri", "30 4 1,15 * 5", "0 0 L * *", "0 22 * * 1-5", "0 0 * * *", "15 14 1 * *"] * 10
    yield ("200 times of a weekday schedule", lambda: walk(cronsim, "*/15 9-17 * * mon-fri", start, n=200),
           lambda: walk(port, "*/15 9-17 * * mon-fri", start, n=200))
    yield ("Next time of 70 expressions", lambda: [walk(cronsim, e, start, n=1) for e in exprs],
           lambda: [walk(port, e, start, n=1) for e in exprs])
    yield ("Last 50 month ends", lambda: walk(cronsim, "0 0 L * *", start, True, 50), lambda: walk(port, "0 0 L * *", start, True, 50))
    yield ("Next five leap days", lambda: walk(cronsim, "0 0 29 2 *", start, n=5), lambda: walk(port, "0 0 29 2 *", start, n=5))
