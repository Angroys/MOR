import datetime
import random

import humanfriendly
import mor_ffi

port = mor_ffi.load("humanfriendly")

LIBRARY = {
    "topic": "formats",
    "purpose": "File sizes, lengths and time spans that people can read and type",
    "license": "MIT",
    "url": "https://github.com/xolox/python-humanfriendly",
    "covers": "`format_size`, `parse_size`, `format_timespan`, `parse_timespan`, `format_length`, `parse_length`, "
              "`format_number` and `round_number`",
    "limits": "Nothing for terminals: no tables, spinners, prompts or colors, and no `parse_date`. Refuses text outside ASCII, "
              "numbers that are not `int` or `float`, lengths over 15 digits and time spans over 18 digits. "
              "The parsers have shorter error messages.",
}


def cases():
    rng = random.Random(13)
    sizes = [0, 1, -1, -5000, 2, 999, 1000, 1001, 1024, 1500, 10**6, 10**24, 10**24 - 1, 1024**8, 1024**8 - 1, 2**53 + 1, 1.0, 0.5, 1e24, 1.1e24,
             999.99, 1.5e6, 1e-9, 1e-3, 0.01, 0.999, 1.004, 1e30, float("nan"), float("inf"), True, None]
    sizes += [rng.randrange(1, 10**rng.randrange(1, 27)) for _ in range(150)]
    sizes += [rng.random() * 10**rng.randrange(-9, 12) for _ in range(200)]
    for n in sizes:
        for keep in (False, True):
            for binary in (False, True):
                yield (f"format_size {n} {keep} {binary}", lambda: humanfriendly.format_size(n, keep, binary),
                       lambda: port.format_size(n, keep, binary))
            yield f"format_length {n} {keep}", lambda: humanfriendly.format_length(n, keep), lambda: port.format_length(n, keep)
            yield f"round_number {n} {keep}", lambda: humanfriendly.round_number(n, keep), lambda: port.round_number(n, keep)
        for decimals in (0, 2, 5):
            yield (f"format_number {n} {decimals}", lambda: humanfriendly.format_number(n, decimals),
                   lambda: port.format_number(n, decimals))
        for detailed in (False, True):
            for most in (3, 1, 0, 9):
                yield (f"format_timespan {n} {detailed} {most}", lambda: humanfriendly.format_timespan(n, detailed, most),
                       lambda: port.format_timespan(n, detailed, most))
    for t in (datetime.timedelta(days=2, seconds=5), datetime.timedelta(microseconds=7), "5", 59.999, 60, 60.004, 119.999, 3600.5):
        yield f"format_timespan {t}", lambda: humanfriendly.format_timespan(t), lambda: port.format_timespan(t)
    units = ["", "b", "bytes", "B", "k", "KB", "kib", "KiBs", "kilobyte", "kibibytes", "kx", "M", "MiB", "gigabytes", "TB", "p", "eib", "ZB",
             "yobibyte", "s", "sec", "secs", "seconds", "m", "min", "mins", "minutes", "h", "hours", "d", "day", "w", "weeks", "y", "years", "ns",
             "us", "ms", "nanosecond", "nm", "mm", "cm", "km", "metre", "meters", "miles", "c", "q", ".", "k 5", "kss", "ss", "i"]
    numbers = ["5", "1.5", "0", "007", "2.50", "123456789012", "1.", ".5", "-3", "", "1.2.3", "99999999999999999999999", "5 6", "1,5", " 4", "٣"]
    texts = [n + rng.choice(["", " ", "  ", "\t", "\x1f"]) + u + rng.choice(["", "", " ", "\n"]) for n in numbers for u in units]
    for t in texts:
        for binary in (False, True):
            yield f"parse_size {t!r} {binary}", lambda: humanfriendly.parse_size(t, binary), lambda: port.parse_size(t, binary)
        yield f"parse_length {t!r}", lambda: humanfriendly.parse_length(t), lambda: port.parse_length(t)
        yield f"parse_timespan {t!r}", lambda: humanfriendly.parse_timespan(t), lambda: port.parse_timespan(t)


def benches():
    rng = random.Random(14)
    sizes = [rng.randrange(1, 10**rng.randrange(2, 13)) for _ in range(500)]
    texts = [f"{rng.randrange(1, 900)}{rng.choice(['.5', ''])} {rng.choice(['KB', 'MiB', 'GB', 'bytes'])}" for _ in range(500)]
    times = [rng.randrange(1, 10**7) for _ in range(500)]
    yield "Format 500 sizes", lambda: [humanfriendly.format_size(n) for n in sizes], lambda: [port.format_size(n) for n in sizes]
    yield "Parse 500 sizes", lambda: [humanfriendly.parse_size(t) for t in texts], lambda: [port.parse_size(t) for t in texts]
    yield "Format 500 time spans", lambda: [humanfriendly.format_timespan(t) for t in times], lambda: [port.format_timespan(t) for t in times]
    yield "Format one number", lambda: humanfriendly.format_number(1234567.891), lambda: port.format_number(1234567.891)
