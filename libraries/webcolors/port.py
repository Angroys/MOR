"""webcolors in Blood: names, hexadecimal values, integer triplets and the HTML 5 parsers."""
import array
from typing import NamedTuple

import mor_ffi

HTML4, CSS2, CSS21, CSS3 = "html4", "css2", "css21", "css3"
_SPECS = {HTML4: 1, CSS2: 1, CSS21: 2, CSS3: 3}


class IntegerRGB(NamedTuple):
    red: int
    green: int
    blue: int


class HTML5SimpleColor(NamedTuple):
    red: int
    green: int
    blue: int


_lib = mor_ffi.Library("webcolors")
_value = _lib.scalar("webcolors_name_to_value", "[u8] u32")
_name = _lib.scalar("webcolors_value_to_name", "u32 u32 mut[u8]")
_parse = _lib.scalar("webcolors_parse_hex", "[u8]")
_write = _lib.function("webcolors_write_hex", "u32 mut[u8]", None)
_legacy = _lib.scalar("webcolors_parse_legacy", "[u8]")
_values = _lib.scalar("webcolors_names_to_values", "[u8] u32 mut[i64]")


def _spec(spec):
    if spec not in _SPECS:
        raise ValueError(f'"{spec}" is not a supported specification')
    return _SPECS[spec]


def _named(name, spec):
    data = name.lower().encode("utf-8", "replace")
    value = _value(data, len(data), _spec(spec))
    if value < 0:
        raise ValueError(f'"{name}" is not defined as a named color in {spec}')
    return value


def _hex(hex_value):
    data = hex_value.encode("utf-8", "replace")
    value = _parse(data, len(data))
    if value < 0:
        raise ValueError(f'"{hex_value}" is not a valid hexadecimal color value.')
    return value


def _text(value):
    out = mor_ffi.ctypes.create_string_buffer(7)
    _write(value, out, 7)
    return out.raw.decode("ascii")


def _name_of(value, spec, shown):
    out = mor_ffi.ctypes.create_string_buffer(32)
    n = _name(value, _spec(spec), out, 32)
    if n < 0:
        raise ValueError(f'"{shown}" has no defined color name in {spec}.')
    return out.raw[:n].decode("ascii")


def _pack(rgb_triplet):
    r, g, b = (0 if v < 0 else 255 if v > 255 else v for v in rgb_triplet)
    if not (isinstance(r, int) and isinstance(g, int) and isinstance(b, int)):
        raise ValueError("the values must be whole numbers")
    return r << 16 | g << 8 | b


def name_to_hex(name, spec=CSS3):
    return _text(_named(name, spec))


def name_to_rgb(name, spec=CSS3):
    v = _named(name, spec)
    return IntegerRGB(v >> 16, v >> 8 & 255, v & 255)


def names_to_rgb(names, spec=CSS3):
    """Not in webcolors: `name_to_rgb` for a list of names in one call. An unknown name gives None."""
    data = "\n".join(names).lower().encode("utf-8", "replace")
    out = array.array("q", bytes(8 * len(names)))
    if data.count(b"\n") != max(len(names) - 1, 0):
        raise ValueError("a name contains a line feed")
    if names:
        _values(data, len(data), _spec(spec), *mor_ffi.view(out))
    return [IntegerRGB(v >> 16, v >> 8 & 255, v & 255) if v >= 0 else None for v in out]


def hex_to_name(hex_value, spec=CSS3):
    _spec(spec)
    return _name_of(_hex(hex_value), spec, hex_value)


def hex_to_rgb(hex_value):
    v = _hex(hex_value)
    return IntegerRGB(v >> 16, v >> 8 & 255, v & 255)


def normalize_hex(hex_value):
    return _text(_hex(hex_value))


def rgb_to_hex(rgb_triplet):
    return _text(_pack(rgb_triplet))


def rgb_to_name(rgb_triplet, spec=CSS3):
    return _name_of(_pack(rgb_triplet), spec, rgb_triplet)


def html5_parse_simple_color(value):
    if not isinstance(value, str) or len(value) != 7 or value[6] == "\n":
        raise ValueError("An HTML5 simple color must be a Unicode string seven characters long.")
    v = _hex(value)
    return HTML5SimpleColor(v >> 16, v >> 8 & 255, v & 255)


def html5_parse_legacy_color(value):
    if not isinstance(value, str) or value == "":
        raise ValueError("HTML5 legacy color parsing requires a Unicode string that is not empty.")
    value = value.strip()
    if not value.isascii() and value.lower().isascii():
        value = value.lower()  # the Kelvin sign
    data = value.encode("utf-8", "surrogatepass")
    v = _legacy(data, len(data))
    if v < 0:
        raise ValueError('HTML5 legacy color parsing forbids "transparent" as a value.')
    return HTML5SimpleColor(v >> 16, v >> 8 & 255, v & 255)
