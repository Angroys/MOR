"""jamo in Blood: Hangul syllables to letters and back, with the function names of the original."""
import mor_ffi

_lib = mor_ffi.Library("jamo")
_split = _lib.bytes_out("jamo_split", "[u8]", lambda n: 3 * n + 16)
_to_hcj = _lib.bytes_out("jamo_to_hcj", "[u8]")
_from_hcj = _lib.scalar("jamo_from_hcj", "u32 u32")
_join = _lib.scalar("jamo_join", "u32 u32 u32")
_POSITIONS = {"lead": 0, "vowel": 1, "tail": 2}


class InvalidJamoError(Exception):
    """The character is not a jamo that the function can use. Unlike the original, it does not print a message."""

    def __init__(self, message, jamo):
        super().__init__(message)
        self.jamo = hex(ord(jamo))


def _text(data):
    return data if isinstance(data, str) else "".join(data)


def h2j(hangul_string):
    return _split(_text(hangul_string).encode("utf-8", "surrogatepass")).decode("utf-8", "surrogatepass")


def hangul_to_jamo(hangul_string):
    return iter(h2j(hangul_string))


def j2hcj(jamo):
    text = _text(jamo)
    try:
        return _to_hcj(text.encode("utf-8", "surrogatepass")).decode("utf-8", "surrogatepass")
    except ValueError:
        raise InvalidJamoError("Not jamo or nameless jamo character", "\0") from None


def jamo_to_hcj(data):
    return iter(j2hcj(data))


def hcj_to_jamo(hcj_char, position="vowel"):
    if position not in _POSITIONS:
        raise InvalidJamoError("No mapping from input to jamo.", hcj_char)
    c = _from_hcj(ord(hcj_char), _POSITIONS[position])
    if c == 0:
        raise InvalidJamoError("Not jamo or nameless jamo character", hcj_char)
    return chr(c)


hcj2j = hcj_to_jamo


def jamo_to_hangul(lead, vowel, tail=""):
    c = _join(ord(lead), ord(vowel), ord(tail) if tail else 0)
    if c == 0:
        raise InvalidJamoError("Could not synthesize characters to Hangul.", "\0")
    return chr(c)


def j2h(lead, vowel, tail=0):
    return jamo_to_hangul(lead, vowel, tail)
