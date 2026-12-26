import random

import pynmea2
import mor_ffi

port = mor_ffi.load("pynmea2")

LIBRARY = {
    "topic": "science",
    "purpose": "Reading GPS receivers (NMEA 0183)",
    "license": "MIT",
    "url": "https://github.com/Knio/pynmea2",
    "covers": "`parse` with checksums for GGA, RMC, GLL, GSA, GSV, VTG, ZDA, HDT, HDG, DBT, DPT and MWV, their fields, "
              "`latitude`, `longitude`, `is_valid`, `datetime` of RMC and `render`, and query sentences",
    "limits": "The other 46 sentence types and those of manufacturers are refused. No stream reader and no file reader, no "
              "`repr` with all fields, and no `datetime` for ZDA. Blood reads the sentence and the position. The other fields "
              "are read in Python, as in the original.",
}
NAMES = list(port.TYPES)


def number(rng):
    return rng.choice(["", "0", f"{rng.uniform(0, 400):.{rng.randrange(4)}f}", str(rng.randrange(100)), "x"])


def line(rng, name=None):
    name = name or rng.choice(NAMES)
    data = []
    for f, _ in port._FIELDS[name]:
        if f == "timestamp":
            data.append(rng.choice(["", "184353.07", "000000", "235959.999", "256199", f"{rng.randrange(24):02}0102"]))
        elif f == "datestamp":
            data.append(rng.choice(["130998", "310226", "", "010100"]))
        elif f in ("lat", "lon"):
            data.append(rng.choice([f"{rng.randrange(180)}{rng.uniform(0, 60):07.4f}", f"{rng.randrange(1, 90):02}{rng.uniform(0, 60):09.6f}",
                                    "", "0", "12", "29.5", "1929."]))
        elif f == "lat_dir":
            data.append(rng.choice("NNSS") if rng.random() < 0.9 else "")
        elif f == "lon_dir":
            data.append(rng.choice("EEWW") if rng.random() < 0.9 else "x")
        elif f in ("status", "mode_indicator", "nav_status", "faa_mode"):
            data.append(rng.choice(["A", "V", "S", ""]))
        else:
            data.append(number(rng))
    data = data[:rng.randrange(len(data) + 1)] if rng.random() < 0.15 else data + ["9"] * (rng.random() < 0.05)
    body = rng.choice(["GP", "GN", "II"]) + name + "," + ",".join(data)
    return body


def seal(body, checksum=None):
    return f"${body}*{pynmea2.NMEASentence.checksum(body) if checksum is None else checksum:02X}"


def attribute(m, name):
    try:
        return getattr(m, name)
    except AttributeError:
        return "no such field"
    except Exception as e:
        return type(e).__name__


def values(m):
    names = [f for f, _ in port._FIELDS.get(getattr(m, "sentence_type", ""), ())]
    if "lat" in names:
        names += ["latitude", "longitude", "latitude_minutes", "longitude_seconds"]
    if m.data and m.sentence_type in ("GGA", "RMC", "GLL", "GSA", "MWV"):
        names.append("is_valid")
    return [m.talker, m.sentence_type, list(m.data), str(m), m.render(False, False, True), m.identifier()] + [attribute(m, n) for n in names]


def cases():
    rng = random.Random(1)
    lines = [(seal(line(rng)), rng.random() < 0.5) for _ in range(400)]
    for _ in range(150):
        body = line(rng)
        lines.append((rng.choice([body, "$" + body, " \t$" + body + "\r\n", seal(body) + "\r\n", seal(body) + " x", seal(body, 0),
                                  seal(body).lower(), seal(body)[:-1], "x" + body, body.replace(",", "*", 1), seal(body) + "\x1c"]),
                      rng.random() < 0.3))
    lines += [(s, False) for s in ["", "$", "hello", "$GPXXX,1", "$CCGPQ,GGA", "$CCGPQ,GGA*2B", "$CCGPQ,GGA,1", "$ccgpq,gga\n",
                                   "$PGRME,15.0,M", "$GPAAM,A", "$GPGGA", "$GPGGA,", "*00", "$P,1", "$GPGGA,1*G0", "GPGGA,é"]]
    for text, check in lines:
        yield f"{text!r} {check}", lambda: values(pynmea2.parse(text, check)), lambda: values(port.parse(text, check))


def benches():
    rng = random.Random(2)
    log = [seal(f"GPGGA,{h:02}{m:02}00.00,4{h % 10}{m:02}.1234,N,01{h % 10}{m:02}.5678,E,1,08,0.9,545.4,M,46.9,M,,")
           for h in range(5) for m in range(60)]
    mixed = [seal(line(rng)) for _ in range(300)]

    def positions(module):
        return [(p.latitude, p.longitude) for p in map(module.parse, log)]
    yield "Positions from 300 lines", lambda: positions(pynmea2), lambda: positions(port)
    yield ("Parse 300 mixed lines", lambda: [len(pynmea2.parse(s).data) for s in mixed],
           lambda: [len(port.parse(s).data) for s in mixed])
    message, other = pynmea2.parse(log[0]), port.parse(log[0])
    yield "Write one sentence", lambda: message.render(), lambda: other.render()
