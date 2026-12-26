"""inflect in Blood: `engine()` with `number_to_words`, `ordinal`, `a` and `an`."""
import ctypes
from decimal import Decimal

import mor_ffi

_lib = mor_ffi.Library("inflect")
_number = _lib.function("inflect_number", "[u8] [u8] mut[u8]")
_article = _lib.bytes_out("inflect_article", "[u8]", lambda n: n + 16)
_ordinal_word = _lib.bytes_out("inflect_ordinal_word", "[u8]", lambda n: n + 16)
_ENDINGS = {1: "st", 2: "nd", 3: "rd"}


class NumOutOfRangeError(Exception):
    pass


def _ascii(text):
    if not isinstance(text, str):
        raise mor_ffi.Unsupported("only text is covered here")
    try:
        data = text.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None
    if b"\n" in data:
        raise mor_ffi.Unsupported("line breaks are not covered")
    return data


class engine:
    def number_to_words(self, num, wantlist=False, group=0, comma=",", andword="and", zero="zero", one="one",
                        decimal="point", threshold=None):
        if (wantlist, group, comma, zero, one, decimal, threshold) != (False, 0, ",", "zero", "one", "point", None):
            raise mor_ffi.Unsupported("only `andword` is covered as an option")
        if andword and not (andword.isascii() and andword.isalpha()):
            raise mor_ffi.Unsupported("`andword` must be a word or empty")
        text = str(num)
        if isinstance(num, (int, float)) and "e" in text.lower():
            text = format(Decimal(text), "f") if text[-1].isdigit() else text
        data = _ascii(text)
        size = 10 * len(data) + 64
        out = (ctypes.c_char * size)()
        n = _number(data, len(data), andword.encode(), len(andword), out, size)
        if n > size:
            out = (ctypes.c_char * n)()
            n = _number(data, len(data), andword.encode(), len(andword), out, n)
        if n == -1:
            raise NumOutOfRangeError
        if n < 0:
            raise mor_ffi.Unsupported("this form of a number is not covered")
        if n == 0:
            _lib.check()
        return ctypes.string_at(out, n).decode()

    def ordinal(self, num):
        text = str(num)
        digits = text[1:] if text.startswith("-") else text
        if digits.isascii() and digits.isdigit():
            last = int(digits[-2:])
            return text + ("th" if last in (11, 12, 13) else _ENDINGS.get(last % 10, "th"))
        if digits[:1].isdigit() or not isinstance(num, str):
            raise mor_ffi.Unsupported("only whole numbers and words are covered")
        if not text:
            raise ValueError("the text is empty")
        return _ordinal_word(_ascii(text)).decode()

    def a(self, text, count=1):
        if type(count) is not int or count != 1:
            raise mor_ffi.Unsupported("another count is not covered")
        data = _ascii(text)
        if not data:
            raise ValueError("the text is empty")
        return _article(data).decode()

    an = a
