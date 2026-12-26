"""Metaphone in Blood: `doublemetaphone` and its short name `dm`."""
import unicodedata

import mor_ffi

_lib = mor_ffi.Library("Metaphone")
_codes = _lib.bytes_out("metaphone_codes", "[u8]")


def _plain(text):
    """Upper case without accents. Every other sign outside ASCII becomes "?", which has no rule either."""
    text = unicodedata.normalize("NFD", text.replace("\xc7", "s").replace("\xe7", "s"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").upper().encode("ascii", "replace")


def doublemetaphone(input):
    if isinstance(input, bytes):
        input = input.decode("utf-8", "ignore")
    text = input.encode() if input.isascii() else _plain(input)
    primary, _, secondary = _codes(text).decode().partition("|")
    return primary, secondary


dm = doublemetaphone
