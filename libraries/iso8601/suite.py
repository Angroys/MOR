import datetime
import random

import iso8601
import mor_ffi

port = mor_ffi.load("iso8601")

LIBRARY = {
    "topic": "dates",
    "purpose": "Read ISO 8601 dates and times",
    "license": "MIT",
    "url": "https://github.com/micktwomey/pyiso8601",
    "covers": "The whole library: `parse_date` with `default_timezone`, `is_iso8601`, `FixedOffset`, `UTC` and `ParseError`",
    "limits": "Python's own `datetime` checks the ranges of the values and builds the result, as in the original.",
}

FIXED = ["", " ", "2007", "2007\n", "2007\n\n", "200701", "200701\n", "2007-01", "2007-1", "2007-111", "2007-1111", "2007-1-1",
         "2007-1-11", "2007-11-1", "2007-01-25", "20070125", "2007-0125", "200701-25", "20070125T12", "20070125 12", "20070125t12",
         "2007-01-25T12:00:00Z", "2007-01-25T12:00:00z", "2007-01-25T12:00:00", "2007-01-25T1200", "2007-01-25T12:3",
         "2007-01-25T123", "2007-01-25T1234", "2007-01-25T12345", "2007-01-25T123456", "2007-01-25T1234567", "2007-01-25T12:34:5",
         "2007-01-25T12:34:5.5", "2007-01-25T12:34.5", "2007-01-25T12:34,25Z", "2007-01-25T12.5", "2007-01-25T1234.5",
         "2007-01-25T12:00:00.", "2007-01-25T12:00:00.Z", "2007-01-25T12:00:00.1", "2007-01-25T12:00:00.123456789",
         "2007-01-25T12:00:00,5+01", "2007-01-25T12:00:00+01:", "2007-01-25T12:00:00+0130", "2007-01-25T12:00:00+01:30",
         "2007-01-25T12:00:00-01:30", "2007-01-25T12:00:00-00:00", "2007-01-25T12:00:00+1", "2007-01-25T12:00:00+24:00",
         "2007-01-25T12:00:00+23:59", "2007-01-25T12:00:00+22:99", "2007-01-25T12:00:00+23:60", "2007-01-25T12:00:00-23:60",
         "2007-01-25T12+02", "2007-01-25T12:3Z", "2007-01-25T12:30+02:0", "2007-01-25T24:00:00", "2007-01-25T23:60:00",
         "2007-01-25T23:59:60", "2007-02-29", "2008-02-29", "2007-13-01", "2007-00-01", "2007-01-00", "0000-01-01", "0001-01-01",
         "9999-12-31T23:59:59.999999", "2007-01-25T12:00:00Z\n", "2007-01-25T12:00:00Z ", " 2007-01-25", "2007-01-25  12:00",
         "2007/01/25", "2007-W05", "2007-025", "\u0662\u0660\u0660\u0667", "2007-01-25\u00a012", "2007-01-25T12:00:00\u2212",
         "2007-01-25T12:00:00.\u0661", "\ud800", "-2007", "+2007-01-01", "12007-01-01", "2007-01-25T12:00:00." + "9" * 28,
         "2007-01-25T12:00:00." + "9" * 29, "2007-01-25T12:00:00." + "9" * 28 + "4", "2007-01-25T12:00:00.12345" + "9" * 40,
         "2007-01-25T12:00:00.123456" + "9" * 40, "2007-01-25T12:00:00.000000" + "9" * 40, "2007-01-25T12:00:00.0000000" + "9" * 40,
         "2007-01-25T12:00:00.000001" + "9" * 21 + "5", "2007-01-25T12:00:00.000001" + "9" * 22 + "5",
         "2007-01-25T12:00:00.000001" + "9" * 22 + "8" + "5", "2007-01-25T12:00:00.000009" + "9" * 27 + "5" + "0" * 30,
         "2007-01-25T12:00:00." + "0" * 5000 + "1", "2007-01-25T12:00:00." + "123" * 3000]


def shown(d):
    return [str(d), d.utcoffset(), d.tzname(), repr(d.tzinfo)]


def valid(rng):
    dash = rng.random() < 0.7
    text = f"{rng.randint(1, 9999):04d}{'-' * dash}{rng.randint(1, 12):02d}{'-' * dash}{rng.randint(1, 28):02d}"
    if rng.random() < 0.1:
        return text
    colon = ":" * (rng.random() < 0.7)
    text += rng.choice("TTT ") + f"{rng.randrange(24):02d}{colon}{rng.randrange(60):02d}"
    if rng.random() < 0.9:
        text += f"{colon}{rng.randrange(60):02d}"
        if rng.random() < 0.5:
            text += rng.choice(".,") + "".join(rng.choices("0123456789", k=rng.choice([1, 3, 6, 9, 30])))
    return text + rng.choice(["", "Z", "Z", f"+{rng.randrange(15):02d}", f"-{rng.randrange(15):02d}{colon}{rng.randrange(60):02d}"])


def cases():
    rng = random.Random(1)
    texts = FIXED + [valid(rng) for _ in range(400)]
    for _ in range(800):  # small changes to good ones
        t = list(valid(rng))
        for _ in range(rng.randint(1, 3)):
            at = rng.randrange(len(t) + 1)
            kind = rng.random()
            if kind < 0.5:
                del t[at:at + 1]
            elif kind < 0.8:
                t[at:at + 1] = rng.choice("0123456789-:+.,TZ \n")
            else:
                t.insert(at, rng.choice("0123456789-:+.,TZ \n"))
        texts.append("".join(t))
    for text in texts:
        yield f"parse {text[:60]!r}", lambda: shown(iso8601.parse_date(text)), lambda: shown(port.parse_date(text))
        yield f"check {text[:60]!r}", lambda: iso8601.is_iso8601(text), lambda: port.is_iso8601(text)
    zone = datetime.timezone(datetime.timedelta(hours=-3), "here")
    for text in ["2007", "2007-01-25T12:00:00", "2007-01-25T12:00:00Z", "2007-01-25T12:00:00+05:00"]:
        for default in (None, zone, 5):
            yield (f"{text!r} with default zone {default}", lambda: shown(iso8601.parse_date(text, default)),
                   lambda: shown(port.parse_date(text, default)))
    for bad in (None, 5, b"2007-01-25", ["2007"]):
        yield f"not text {bad!r}", lambda: iso8601.parse_date(bad), lambda: port.parse_date(bad)
        yield f"check {bad!r}", lambda: iso8601.is_iso8601(bad), lambda: port.is_iso8601(bad)


def benches():
    rng = random.Random(2)
    stamps = [f"{rng.randint(1970, 2040)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T{rng.randrange(24):02d}:"
              f"{rng.randrange(60):02d}:{rng.randrange(60):02d}" for _ in range(500)]
    zulu = [s + "Z" for s in stamps]
    offsets = [f"{s}.{rng.randrange(1000):03d}+0{rng.randrange(10)}:00" for s in stamps]
    dates = [s[:10] for s in stamps]
    for label, texts in (("Read 500 times in UTC", zulu), ("Read 500 times with a fraction and an offset", offsets),
                         ("Read 500 dates", dates)):
        yield label, lambda: [iso8601.parse_date(t) for t in texts], lambda: [port.parse_date(t) for t in texts]
    mixed = [t if i % 2 else t[:-3] + "x" for i, t in enumerate(zulu)]
    yield ("Check 500 texts", lambda: [iso8601.is_iso8601(t) for t in mixed], lambda: [port.is_iso8601(t) for t in mixed])
