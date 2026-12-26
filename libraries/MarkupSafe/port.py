"""MarkupSafe in Blood: `escape`, `escape_silent` and `Markup.striptags`."""
import mor_ffi

_lib = mor_ffi.Library("MarkupSafe")
_escape = _lib.bytes_out("markupsafe_escape", "[u8]", lambda n: n + n // 4 + 64)
_striptags = _lib.bytes_out("markupsafe_striptags", "[u8]", lambda n: n + 1)


def _utf8(s):
    try:
        return s.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("text with lone surrogates") from None


class Markup(str):
    """Text that is safe for HTML. Only marks the text, without the string methods of the original."""
    __slots__ = ()

    def __html__(self):
        return self

    def striptags(self):
        return str(_striptags(_utf8(self)), "utf-8")


def escape(s):
    if type(s) is not str:
        if hasattr(s, "__html__"):
            return Markup(s.__html__())
        s = str(s)
    return Markup(_escape(_utf8(s)), "utf-8")


def escape_silent(s):
    return Markup() if s is None else escape(s)
