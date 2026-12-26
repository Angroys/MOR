"""syllapy in Blood: `count(word)`."""
import mor_ffi

_lib = mor_ffi.Library("syllapy")
_count = _lib.scalar("syllapy_count", "[u8]")


class _Letters(dict):
    """The rules only ask whether a character outside ASCII is a space or a digit. No known word has one."""

    def __missing__(self, code):
        c = chr(code)
        self[code] = r = c if code < 128 else " " if c.isspace() else "0" if c.isdecimal() else "\xff"
        return r


_letters = _Letters()


def count(word):
    if not isinstance(word, str):
        return 0
    if not word.isascii():
        word = word.lower().translate(_letters)
    data = word.encode("latin-1")
    return _count(data, len(data)) - 1
