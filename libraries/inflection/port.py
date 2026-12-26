"""inflection in Blood, with the function names of the original."""
import unicodedata

import mor_ffi

_lib = mor_ffi.Library("inflection")
_size = lambda n: 2 * n + 16
_run = _lib.bytes_out("inflection_run", "[u8] u32", _size)
_parameterize = _lib.bytes_out("inflection_parameterize", "[u8] u32", _size)


def _ascii(text):
    try:
        data = text.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None
    if b"\n" in data:
        raise mor_ffi.Unsupported("line breaks are not covered")
    return data


def camelize(string, uppercase_first_letter=True):
    return _run(_ascii(string), 3 if uppercase_first_letter else 4).decode()


def dasherize(word):
    return word.replace("_", "-")


def humanize(word):
    return _run(_ascii(word), 5).decode()


def ordinal(number):
    return _run(str(abs(int(number))).encode(), 8).decode()[-2:]


def ordinalize(number):
    return f"{number}{ordinal(number)}"


def parameterize(string, separator="-"):
    if len(separator) > 1 or separator.isalnum() or not separator.isascii() or separator == "\n":
        raise mor_ffi.Unsupported("the separator must be empty or one ASCII sign")
    text = transliterate(string).encode()
    return _parameterize(text, ord(separator) if separator else 0).decode()


def pluralize(word):
    return _run(_ascii(word), 0).decode()


def singularize(word):
    return _run(_ascii(word), 1).decode()


def tableize(word):
    return _run(_ascii(word), 7).decode()


def titleize(word):
    return _run(_ascii(word), 6).decode()


def transliterate(string):
    return unicodedata.normalize("NFKD", string).encode("ascii", "ignore").decode("ascii")


def underscore(word):
    return _run(_ascii(word), 2).decode()
