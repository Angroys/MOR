import datetime
import itertools
import random

import croniter
import mor_ffi

port = mor_ffi.load("croniter")

LIBRARY = {
    "topic": "dates",
    "purpose": "The next and previous times of a cron expression",
    "license": "MIT",
    "url": "https://github.com/pallets-eco/croniter",
    "covers": "`croniter` with all its iteration methods, `is_valid`, `match`, `match_range` and `croniter_range`, for 5, 6 "
              "and 7 fields with names, ranges, steps, `L`, `W`, `#` and aliases",
    "limits": "No time zones with daylight saving time, only naive times and fixed offsets. No hashed or random fields, no "
              "`strict` and no `expand_from_start_time`.",
}

DT = datetime.datetime
SIZES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7), (0, 59), (1970, 2099)]
NAMES = {3: "jan feb mar apr may jun jul aug sep oct nov dec".split(), 4: "sun mon tue wed thu fri SAT".split()}
FIXED = ["* * * * *", "*/5 * * * *", "0 0 1 * *", "0 0 31 * *", "0 0 30,31 * *", "0 0 29 2 *", "0 0 30 2 *", "0 0 l * *",
         "0 0 L 2 *", "0 0 28-l * *", "0 0 5,l * *", "0 0 13 * 5", "0 0 13 * fri#2", "0 0 * * l5", "0 0 * * L7", "0 0 * * l8",
         "0 0 * * 5#5", "0 0 * * 1-5#1", "0 0 * * mon-fri#3", "0 0 * * mon-5#3", "0 0 * * 5-5#2", "0 0 15 * 5-5#2",
         "0 0 * * 1,5#2", "0 0 * * 5,5#2", "0 0 * * *,5#2", "0 0 1 * 0-6,5#2", "0 0 15w * *", "0 0 w1 * *", "0 0 31W * *",
         "0 0 1w,5 * *", "0 0 0w * *", "0 0 32w * *", "0 0 15w * 1", "0 0 15w * fri#3", "0 0 ? * 1", "0 0 1 * ?", "? * * * *",
         "5-5 * * * *", "5-5/7 * * * *", "50-10/7 * * * *", "50-10 22-3/2 * * *", "* * 28-3/2 * *", "0 0 * nov-feb *",
         "0 0 * * fri-mon", "0 0 * * 5-7", "0 0 * * 7", "0 0 * * 0-7", "0 0 * * 7-7", "59/3 * * * *", "10/15 * * * *",
         "* * 31/2 * *", "0 0 */31 * *", "0 0 1-31 * 1", "0 0 */2 * 1", "0 0 1 * */2", "0 0 1-31 * 0-6", "0 0 1 * 0-6",
         "*,5 * * * *", "0 0 *,5 * 1", "@daily", "@HOURLY", "@weekly", "@monthly", "@yearly", "@annually", "@midnight", "@never",
         "@daily ", "", " ", "* * * *", "* * * * * * * *", "60 * * * *", "* 24 * * *", "* * 32 * *", "* * 0 * *", "* * * 13 *",
         "* * * 0 *", "* * * * 8", "-1 * * * *", "1- * * * *", "1-60 * * * *", "*/0 * * * *", "*/ * * * *", "*/a * * * *",
         "*/5/5 * * * *", "1,,2 * * * *", ",1 * * * *", "1, * * * *", "a * * * *", "* * * foo *", "* * * * foo#2", "* * * * 5#6",
         "* * * * 5#0", "* * * * 5#", "* * * * #5", "* * * * jan#2", "* * * * 1-5/2#3", "* * * * l", "h * * * *", "h/5 * * * *",
         "r * * * *", "\u0665 * * * *", "* * * * m\u00f6n", "005 * * * *", "99999999999999999999999 * * * *",
         "*/99999999999999999999 * * * *", "1-5/99999999999999 * * * *", "*-5 * * * *", "1-5-7 * * * *", "1/2-5 * * * *",
         "*\t*\n*  * *", "* * * jan-mar,dec sun", "0 0 l/2 * *", "0 0 l-5 * *", "0 0 5-l/3 * *", "0 0 31-l * *",
         "* * * * * */10", "30 * * * * 15", "* * * * * 60", "0 0 1 1 * 0 2030", "0 0 1 1 * 0 1990-1995", "0 0 1 1 * 0 2030-2020",
         "0 0 1 1 * 0 2020-2020", "0 0 1 1 * 0 1970-2099", "0 0 1 1 * 0 2020/10", "0 0 29 2 * 0 2025", "0 0 1 1 * 0 1969",
         "0 0 1 1 * 0 */7", "0 0 1 1 * 0 *,2020", "*/20 5 * * * *", "0 */6 1 1,7 * 30 2000-2050/5"]


def field(rng, i):
    lo, hi = SIZES[i]

    def value():
        if i in NAMES and rng.random() < 0.3:
            return rng.choice(NAMES[i])
        return str(rng.randint(lo, hi) if i < 6 else rng.randint(1995, 2050))

    kind = rng.random()
    if kind < 0.35:
        return "*"
    if kind < 0.45:
        return f"*/{rng.randint(1, 20)}"
    parts = []
    for _ in range(rng.choice([1, 1, 2, 3])):
        k = rng.random()
        if k < 0.5:
            parts.append(value())
        elif k < 0.75:
            parts.append(f"{value()}-{value()}")
        elif k < 0.9:
            parts.append(f"{value()}-{value()}/{rng.randint(1, 9)}")
        elif i == 2 and k < 0.95:
            parts.append("l")
        else:
            parts.append(f"{value()}/{rng.randint(1, 9)}")
    if i == 4 and rng.random() < 0.25:
        return ",".join(f"{value()}#{rng.randint(1, 5)}" for _ in parts)
    if i == 2 and rng.random() < 0.1:
        return f"{rng.randint(1, 31)}w"
    return ",".join(parts)


def walk(m, expr, start, n=4, **options):
    c = m.croniter(expr, start, ret_type=DT, **options)
    return [str(c.get_next()) for _ in range(n)] + [str(c.get_prev()) for _ in range(n + 1)] + [c.get_current(float)]


def cases():
    rng = random.Random(1)

    def start():
        d = DT(1990, 1, 1) + datetime.timedelta(seconds=rng.randrange(60 * 365 * 86400), microseconds=rng.choice([0, 0, 1, 999999]))
        return d.replace(tzinfo=datetime.timezone(datetime.timedelta(minutes=rng.choice([0, 60, -330, 345])))) \
            if rng.random() < 0.2 else d

    random_ones = [" ".join(field(rng, i) for i in range(rng.choice([5, 5, 5, 6, 7]))) for _ in range(900)]
    for expr in FIXED + random_ones:
        yield f"valid {expr!r}", lambda: croniter.croniter.is_valid(expr), lambda: port.croniter.is_valid(expr)
        for options in ({}, rng.choice([{"day_or": False}, {"implement_cron_bug": True}, {"max_years_between_matches": 3},
                                        {"second_at_beginning": True}])):
            s = start()
            yield f"{expr!r} from {s!r} {options}", lambda: walk(croniter, expr, s, **options), lambda: walk(port, expr, s, **options)
        s = start().replace(second=0, microsecond=0)
        yield f"match {expr!r} {s}", lambda: croniter.croniter.match(expr, s), lambda: port.croniter.match(expr, s)
        e = s + datetime.timedelta(hours=30)
        yield f"match range {expr!r} {s}", lambda: croniter.croniter.match_range(expr, s, e), \
            lambda: port.croniter.match_range(expr, s, e)
        e = s + datetime.timedelta(days=rng.choice([-40, 40, 800]))
        yield f"range {expr!r} {s} {e}", lambda: list(map(str, itertools.islice(croniter.croniter_range(s, e, expr), 20))), \
            lambda: list(map(str, itertools.islice(port.croniter_range(s, e, expr), 20)))
    for s in [0, 1.5, -1.25, 1e9 + 0.1234567, 1700000000, True, 1e18, float("nan"), float("inf"), "x", DT(9999, 12, 31, 23, 59),
              DT(1, 1, 1), DT(9990, 5, 5), DT(20, 1, 1)]:
        for expr in ("*/7 * * * *", "0 0 29 2 *", "* * * * * *", "0 0 1 1 * 0 2000"):
            for back in (False, True):
                def run(m):
                    c = m.croniter(expr, s, is_prev=back)
                    return [next(c), next(c), c.get_current()]
                yield f"{expr!r} from {s!r} back={back}", lambda: run(croniter), lambda: run(port)
    for years in (0, -1, True, 1.5, 1, 10 ** 9):
        def limited(m):
            return list(itertools.islice(m.croniter("0 0 29 2 *", 0, max_years_between_matches=years).all_next(), 5))
        yield f"at most {years} years", lambda: limited(croniter), lambda: limited(port)
    yield ("until the end", lambda: list(croniter.croniter("0 0 1 1 * 0 1980/50", 0, max_years_between_matches=99).all_next()),
           lambda: list(port.croniter("0 0 1 1 * 0 1980/50", 0, max_years_between_matches=99).all_next()))
    yield ("not text", lambda: croniter.croniter(5, 0), lambda: port.croniter(5, 0))
    yield ("numbers", lambda: list(croniter.croniter_range(0, 7200, "*/9 * * * *")),
           lambda: list(port.croniter_range(0, 7200, "*/9 * * * *")))


def benches():
    start = DT(2024, 1, 1)

    def times(m, expr, n):
        c = m.croniter(expr, start)
        return [c.get_next(DT) for _ in range(n)]

    exprs = ["*/5 * * * *", "0 9-17 * * mon-fri", "30 4 1,15 * 5", "0 0 l * *", "0 22 * * 1-5", "@daily", "15 14 1 * *"] * 10
    yield ("200 times of a weekday schedule", lambda: times(croniter, "*/15 9-17 * * mon-fri", 200),
           lambda: times(port, "*/15 9-17 * * mon-fri", 200))
    yield "Next time of 70 expressions", lambda: [times(croniter, e, 1) for e in exprs], lambda: [times(port, e, 1) for e in exprs]
    yield ("Next five leap days", lambda: times(croniter, "0 0 29 2 *", 5), lambda: times(port, "0 0 29 2 *", 5))
    yield ("Check 70 expressions", lambda: [croniter.croniter.is_valid(e) for e in exprs],
           lambda: [port.croniter.is_valid(e) for e in exprs])
