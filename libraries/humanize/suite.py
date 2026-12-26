import random
from decimal import Decimal

import humanize
import mor_ffi

port = mor_ffi.load("humanize")

LIBRARY = {
    "topic": "formats",
    "purpose": "Numbers that people can read, such as `1.2 million`",
    "license": "MIT",
    "url": "https://github.com/python-humanize/humanize",
    "covers": "`naturalsize`, `intcomma`, `intword`, `ordinal` and `apnumber`",
    "limits": "English only. No dates and times, `fractional`, `scientific`, `metric` or `clamp`. Formats must look like `%.1f`. "
              "Checking the type of a value and the ten words of `apnumber` stay in Python. "
              "It is not faster than the original, because each call from Python costs more than the short work it does.",
}


def cases():
    rng = random.Random(11)
    values = [0, 1, -1, 2, 3, 4, 11, 12, 13, 21, 101, 111, 112, -11, -12, 999, 1000, 1023, 1024, 1025, 999949, 999950, 999999, 1000000,
              10**15, 10**27, 10**30, 10**33 - 1, 10**34 * 3, 10**99, 10**100, 10**102, 999950 * 10**30, 2**63, True, False, 0.0, -0.0, 0.5,
              1.5, 999.5, 1023.99, 1234.5678, 1e16, 1e22, 1.5e300, 1e-7, float("inf"), float("-inf"), float("nan"), "12", "1,234.5", "-1000",
              "abc", "", " 7 ", "1e5", "1_000", "nan", None, [], Decimal("12.5"), "٣", 10**400, 0.05, 2.5, 1050000, 1150000, 1250000]
    values += [rng.randrange(-10**rng.randrange(1, 40), 10**rng.randrange(1, 40)) for _ in range(250)]
    values += [rng.uniform(-1, 1) * 10**rng.randrange(0, 20) for _ in range(250)]
    values += [1000**k for k in range(1, 11)] + [1024**k for k in range(1, 11)] + [1000**k - 1 for k in range(1, 11)]
    for v in values:
        shown = repr(v)[:40]
        for binary, gnu in ((False, False), (True, False), (False, True)):
            yield (f"naturalsize {shown} {binary} {gnu}", lambda: humanize.naturalsize(v, binary, gnu),
                   lambda: port.naturalsize(v, binary, gnu))
        yield f"naturalsize %.3f {shown}", lambda: humanize.naturalsize(v, format="%.3f"), lambda: port.naturalsize(v, format="%.3f")
        for digits in (None, 0, 2):
            yield f"intcomma {shown} {digits}", lambda: humanize.intcomma(v, digits), lambda: port.intcomma(v, digits)
        for format in ("%.1f", "%.0f", "%.3f"):
            yield f"intword {shown} {format}", lambda: humanize.intword(v, format), lambda: port.intword(v, format)
        yield f"ordinal {shown}", lambda: humanize.ordinal(v), lambda: port.ordinal(v)
        yield f"apnumber {shown}", lambda: humanize.apnumber(v), lambda: port.apnumber(v)


def benches():
    rng = random.Random(12)
    sizes = [rng.randrange(1, 10**rng.randrange(2, 13)) for _ in range(500)]
    yield "naturalsize of 500 sizes", lambda: [humanize.naturalsize(n) for n in sizes], lambda: [port.naturalsize(n) for n in sizes]
    yield "intword of 500 numbers", lambda: [humanize.intword(n) for n in sizes], lambda: [port.intword(n) for n in sizes]
    yield "intcomma of 500 numbers", lambda: [humanize.intcomma(n) for n in sizes], lambda: [port.intcomma(n) for n in sizes]
    yield "ordinal of 500 numbers", lambda: [humanize.ordinal(n) for n in sizes], lambda: [port.ordinal(n) for n in sizes]
