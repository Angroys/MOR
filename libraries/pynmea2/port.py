"""pynmea2 in Blood: `parse` for the common GPS sentences."""
import datetime
from decimal import Decimal

import mor_ffi

_lib = mor_ffi.Library("pynmea2")
_parse = _lib.function("nmea_parse", "[u8] bool")
_checksum = _lib.scalar("nmea_checksum", "[u8]")
_degrees = _lib.scalar("nmea_degrees", "[u8]", "f64")
_LOW = 2 ** 20 - 1


class ParseError(ValueError):
    def __init__(self, message, data):
        super().__init__((message, data))


class SentenceTypeError(ParseError):
    pass


class ChecksumError(ParseError):
    pass


def _time(s):
    rest = s[6:]
    return datetime.time(int(s[0:2]), int(s[2:4]), int(s[4:6]), rest and int(float(rest) * 1000000) or 0,
                         tzinfo=datetime.timezone.utc)


def _date(s):
    return datetime.datetime.strptime(s, "%d%m%y").date()


# The fields of each sentence, and how to read them, are from pynmea2 (MIT).
_FIELDS = {
    "GGA": (("timestamp", _time), ("lat", None), ("lat_dir", None), ("lon", None), ("lon_dir", None), ("gps_qual",
        int), ("num_sats", None), ("horizontal_dil", None), ("altitude", float), ("altitude_units", None), ("geo_sep",
        None), ("geo_sep_units", None), ("age_gps_data", None), ("ref_station_id", None)),
    "RMC": (("timestamp", _time), ("status", None), ("lat", None), ("lat_dir", None), ("lon", None), ("lon_dir",
        None), ("spd_over_grnd", float), ("true_course", float), ("datestamp", _date), ("mag_variation", None),
        ("mag_var_dir", None), ("mode_indicator", None), ("nav_status", None)),
    "GLL": (("lat", None), ("lat_dir", None), ("lon", None), ("lon_dir", None), ("timestamp", _time), ("status",
        None), ("faa_mode", None)),
    "GSA": (("mode", None), ("mode_fix_type", None), ("sv_id01", None), ("sv_id02", None), ("sv_id03", None),
        ("sv_id04", None), ("sv_id05", None), ("sv_id06", None), ("sv_id07", None), ("sv_id08", None), ("sv_id09",
        None), ("sv_id10", None), ("sv_id11", None), ("sv_id12", None), ("pdop", None), ("hdop", None), ("vdop",
        None)),
    "GSV": (("num_messages", None), ("msg_num", None), ("num_sv_in_view", None), ("sv_prn_num_1", None),
        ("elevation_deg_1", None), ("azimuth_1", None), ("snr_1", None), ("sv_prn_num_2", None), ("elevation_deg_2",
        None), ("azimuth_2", None), ("snr_2", None), ("sv_prn_num_3", None), ("elevation_deg_3", None), ("azimuth_3",
        None), ("snr_3", None), ("sv_prn_num_4", None), ("elevation_deg_4", None), ("azimuth_4", None), ("snr_4",
        None)),
    "VTG": (("true_track", float), ("true_track_sym", None), ("mag_track", Decimal), ("mag_track_sym", None),
        ("spd_over_grnd_kts", Decimal), ("spd_over_grnd_kts_sym", None), ("spd_over_grnd_kmph", float),
        ("spd_over_grnd_kmph_sym", None), ("faa_mode", None)),
    "ZDA": (("timestamp", _time), ("day", int), ("month", int), ("year", int), ("local_zone", int),
        ("local_zone_minutes", int)),
    "HDT": (("heading", Decimal), ("hdg_true", None)),
    "HDG": (("heading", Decimal), ("deviation", Decimal), ("dev_dir", None), ("variation", Decimal), ("var_dir",
        None)),
    "DBT": (("depth_feet", Decimal), ("unit_feet", None), ("depth_meters", Decimal), ("unit_meters", None),
        ("depth_fathoms", Decimal), ("unit_fathoms", None)),
    "DPT": (("depth", Decimal), ("offset", Decimal), ("range", Decimal)),
    "MWV": (("wind_angle", Decimal), ("reference", None), ("wind_speed", Decimal), ("wind_speed_units", None),
        ("status", None)),
}
_OTHERS = frozenset("""AAM ALK ALM APA APB BEC BOD BWC BWR BWW DBS DTM GBS GNS GRS GST HDM HSC MDA MTW MWD OSD R00 RMA RMB ROT RPM
RSA RTE STN TLL TRF TTM TXT VBW VDR VHW VLW VPW VWR VWT WCV WNC WPL XDR XTE""".split())


class NMEASentence:
    def __init__(self, kind, talker, sentence_type, data):
        self.talker, self.sentence_type, self.data = talker, sentence_type, data
        self._head = {1: f"{talker}{sentence_type},", 2: f"{talker}Q,{sentence_type}", 3: f"P{sentence_type}"}[kind]
        if kind == 2:
            self.talker, self.listener = talker[:2], talker[2:]
        elif kind == 3:
            self.manufacturer = sentence_type
            del self.talker, self.sentence_type

    def identifier(self):
        return self._head

    def render(self, checksum=True, dollar=True, newline=False):
        text = self._head + ",".join(self.data)
        if checksum:
            raw = text.encode()
            text += "*%02X" % _checksum(raw, len(raw))
        return ("$" if dollar else "") + text + ("\r\n" if newline is True else newline or "")

    def __str__(self):
        return self.render()


def _field(i, convert):
    def get(self):
        value = self.data[i] if i < len(self.data) else ""
        if convert is None:
            return value
        if value == "":
            return None
        try:
            return convert(value)
        except Exception:  # like the original, a value that cannot be read stays text
            return value

    def put(self, value):
        self.data[i] = str(value)
    return property(get, put)


def _position(name, plus, minus):
    def get(self):
        text = getattr(self, name)
        value = 0.0
        if text and text != "0":
            if not text.isascii():
                raise mor_ffi.Unsupported("only ASCII text is covered")
            raw = text.encode()
            value = _degrees(raw, len(raw))
            if value < 0:
                raise ValueError(f"Geographic coordinate value '{text}' is not valid DDDMM.MMM")
        side = getattr(self, name + "_dir")
        return value if side == plus else -value if side == minus else 0.0
    return property(get)


def _valid(self):
    if type(self) is TYPES["GGA"]:
        return self.gps_qual in range(1, 6)
    if type(self) is TYPES["GSA"]:
        return int(self.mode_fix_type) in (2, 3)
    ok = self.status == "A"
    if type(self) is TYPES["RMC"]:
        if len(self.data) > 11:
            ok &= self.mode_indicator in tuple("ADEFMPRS")
        if len(self.data) > 12:
            ok &= self.nav_status in tuple("SCU")
    return ok


def _sentence(name, fields):
    members = {f: _field(i, convert) for i, (f, convert) in enumerate(fields)}
    if "lat" in members:
        members["latitude"], members["longitude"] = _position("lat", "N", "S"), _position("lon", "E", "W")
        for axis in ("latitude", "longitude"):
            members[axis + "_minutes"] = property(lambda self, axis=axis: abs(getattr(self, axis) * 60.) % 60.)
            members[axis + "_seconds"] = property(lambda self, axis=axis: abs(getattr(self, axis) * 3600.) % 60.)
    if name == "RMC":
        members["datetime"] = property(lambda self: datetime.datetime.combine(self.datestamp, self.timestamp))
    if name in ("GGA", "RMC", "GLL", "GSA", "MWV"):
        members["is_valid"] = property(_valid)
    return type(name, (NMEASentence,), members)


TYPES = {name: _sentence(name, fields) for name, fields in _FIELDS.items()}


def parse(line, check=False):
    if not line.isascii():
        raise mor_ffi.Unsupported("only ASCII text is covered")
    raw = line.encode()
    found = _parse(raw, len(raw), bool(check))
    if found <= 0:
        if found == -1:
            raise ParseError("could not parse data", line)
        if found == -2:
            raise mor_ffi.Unsupported("the line is too long")
        if not found:
            _lib.check()
        raise ChecksumError("checksum does not match" if found == -3 else "strict checking requested but checksum missing", line)
    kind, start, data, end = found & 3, found >> 2 & _LOW, found >> 22 & _LOW, found >> 42
    if kind == 1:
        name = line[start + 2:start + 5].upper()
        cls = TYPES.get(name)
        if cls is None:
            if name in _OTHERS:
                raise mor_ffi.Unsupported(f"{name} sentences are not covered")
            raise SentenceTypeError(f"Unknown sentence type {name}", line)
        return cls(1, line[start:start + 2].upper(), name, line[data:end].split(","))
    if kind == 2:
        return NMEASentence(2, line[start:start + 4].upper(), line[start + 6:start + 9].upper(), [])
    raise mor_ffi.Unsupported("sentences of a manufacturer are not covered")
