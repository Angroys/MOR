"""toml in Blood: `loads` and `load`. Blood reads the text, and Python's `json` makes the objects."""
import datetime
import json
import os

import mor_ffi

_lib = mor_ffi.Library("toml")
_to_json = _lib.bytes_out("toml_to_json", "[u8]")


class TomlDecodeError(ValueError):
    pass


class TomlTz(datetime.tzinfo):
    def __init__(self, toml_offset):
        self._raw_offset = "+00:00" if toml_offset == "Z" else toml_offset
        self._sign = -1 if self._raw_offset[0] == "-" else 1
        self._hours = int(self._raw_offset[1:3])
        self._minutes = int(self._raw_offset[4:6])

    def __deepcopy__(self, memo):
        return self.__class__(self._raw_offset)

    def tzname(self, dt):
        return "UTC" + self._raw_offset

    def utcoffset(self, dt):
        return self._sign * datetime.timedelta(hours=self._hours, minutes=self._minutes)

    def dst(self, dt):
        return datetime.timedelta(0)


def _moment(table):
    parts = table.get("\0d")
    if parts is None:
        return table
    if len(parts) == 3:
        return datetime.date(*parts)
    if len(parts) == 4:
        return datetime.time(*parts)
    *numbers, zone = parts
    return datetime.datetime(*numbers, None if zone is None else TomlTz(zone))


def loads(s, _dict=dict, decoder=None):
    if decoder is not None or _dict is not dict:
        raise mor_ffi.Unsupported("other decoders and dictionaries")
    if not isinstance(s, str):
        raise TypeError("Expecting something like a string")
    try:
        data = s.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None
    try:
        text = _to_json(data)
    except ValueError:
        raise TomlDecodeError("the text is not valid TOML") from None
    return json.loads(text[1:], object_hook=_moment if text[:1] == b"D" else None)


def load(f, _dict=dict, decoder=None):
    if isinstance(f, (str, bytes, os.PathLike)):
        with open(f, encoding="utf-8") as file:
            return loads(file.read(), _dict, decoder)
    if isinstance(f, list):
        raise mor_ffi.Unsupported("a list of files")
    if not hasattr(f, "read"):
        raise TypeError("You can only load a file descriptor, filename or list")
    return loads(f.read(), _dict, decoder)
