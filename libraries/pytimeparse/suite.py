import random

from pytimeparse import parse
import mor_ffi

port = mor_ffi.load("pytimeparse")

LIBRARY = {
    "topic": "dates",
    "purpose": "Seconds from text such as \"1h 32m\"",
    "license": "MIT",
    "url": "https://github.com/wroberts/pytimeparse",
    "covers": "`parse` (`timeparse`) with `granularity`",
    "limits": "ASCII text only, up to 12 digits before and 9 after the dot in one number.",
}


def cases():
    rng = random.Random(1)
    texts = """32m|2h32m|3d2h32m|1w3d2h32m|1w 3d 2h 32m|1 w 3 d 2 h 32 m|4:13|4:13:02|4:13:02.266|2:04:13:02.266|2 days, 4:13:02
2 days, 4:13:02.266|5hr, 34m, 56s|5 hours, 34 minutes, 56 seconds|5 hrs|2 days, 5 hours|1.2 minutes|172 hr|1.75 s|1.75 sec
:22|-1h|+32m|- 32 m|+-1m||abc|1|1.5|1:2|1:234|100:10|2-04:13:02|2-4:13:02|1w2d3:04:05|1w,2d/3:04:05|1h,|1s,|1h,,2m|1,h
1 week|2 wks 1 dy|3 DYS|1H 2MiN|1.5.2 h|1.5.2 s|.5h|5.h|.h|1.h1.m1.s|0h|00:00|:00|:5|:05.5|:05.|1:05.25|1h2m3|2m1h|1h 1h|1 0h
1.1w 1.1d 1.1h 1.1m|0.1w0.2d0.3h0.4m0.5s|123456789012h|1234567890123456h|1.12345678901h|1.12345678901h 1.5s|1:30 |1:30x| 1 h
1:30:|1h:30|3d 1:30|3d 1:30:00|1.5d 1:30:00|1.5d 1:30:00.5|1.5.5d 1:30:00|1w 1:30:00 s|1 minutess|1 mi|1 seconds/|1/m""".replace(
        "\n", "|").split("|")
    texts += ["1h\n", "\t1h", "1\x1ch", "1:30\n", "١h", "1ſ", "1h\0", "9" * 13 + "s"]
    units = ["w", "wk", "weeks", "d", "days", "h", "hrs", "Hour", "m", "min", "minutes", "s", "sec", "seconds", ":", ",", "/", " ", "", "-"]
    for _ in range(400):
        texts.append("".join(rng.choice([str(rng.randrange(100)), f"{rng.uniform(0, 99):.{rng.randrange(1, 6)}f}", "05"]) +
                             rng.choice(["", " "]) + rng.choice(units) + rng.choice(["", " ", ", "])
                             for _ in range(rng.randrange(1, 5))))
    for _ in range(200):
        part = [f"{rng.uniform(0, 50):.{rng.randrange(0, 4)}f}{rng.choice(u)}" for u in
                (["w", " weeks"], ["d", " days"], ["h", " hrs"], ["m", " mins"], ["s", " secs"]) if rng.random() < 0.6]
        texts.append(rng.choice(["", " ", ", ", "/"]).join(part))
    for t in texts:
        for g in ("seconds", "minutes"):
            yield f"{t!r} {g}", lambda: parse(t, g), lambda: port.parse(t, g)
    yield "number", lambda: parse(5), lambda: port.parse(5)


def benches():
    texts = ["32m", "2h32m", "1w3d2h32m", "5 hours, 34 minutes, 56 seconds", "4:13:02.266", "2 days, 4:13:02", "1.2 minutes"] * 30
    bad = ["not a duration"] * 200
    yield "210 durations", lambda: [parse(t) for t in texts], lambda: [port.parse(t) for t in texts]
    yield "200 texts that are no durations", lambda: [parse(t) for t in bad], lambda: [port.parse(t) for t in bad]
    yield "One short text", lambda: parse("32m"), lambda: port.parse("32m")
