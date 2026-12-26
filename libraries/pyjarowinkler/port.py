"""pyjarowinkler in Blood: Jaro and Jaro-Winkler similarity and distance."""
from unicodedata import normalize

import mor_ffi

_lib = mor_ffi.Library("pyjarowinkler")
_similarity = _lib.scalar("pyjarowinkler_similarity", "[u32] [u32] f64", "f64")


class JaroDistanceError(ValueError):
    pass


def _clean(word, norm_case, norm_utf8):
    if not isinstance(word, str):
        raise JaroDistanceError("Argument must be a string.")
    if norm_utf8 and not word.isascii():
        word = normalize("NFC", word)
    if norm_case:
        word = word.casefold()
    word = word.strip()
    return word.encode("utf-32-le", "surrogatepass"), len(word)


def _run(first, second, scaling, norm_case, norm_utf8, norm_ambiguous):
    if norm_ambiguous:
        raise mor_ffi.Unsupported("norm_ambiguous is not covered")
    return _similarity(*_clean(first, norm_case, norm_utf8), *_clean(second, norm_case, norm_utf8), scaling)


def _checked(scaling):
    if scaling > 0.25 or scaling < 0:
        raise JaroDistanceError("Provided value for scaling factor is invalid.")
    return scaling


def get_jaro_similarity(first, second, decimals=2, norm_case=False, norm_utf8=False, norm_ambiguous=False):
    return round(_run(first, second, 0.0, norm_case, norm_utf8, norm_ambiguous), decimals)


def get_jaro_distance(first, second, decimals=2, norm_case=False, norm_utf8=False, norm_ambiguous=False):
    return round(1 - _run(first, second, 0.0, norm_case, norm_utf8, norm_ambiguous), decimals)


def get_jaro_winkler_similarity(first, second, scaling=0.1, decimals=2, norm_case=False, norm_utf8=False,
                                norm_ambiguous=False):
    return round(_run(first, second, _checked(scaling), norm_case, norm_utf8, norm_ambiguous), decimals)


def get_jaro_winkler_distance(first, second, scaling=0.1, decimals=2, norm_case=False, norm_utf8=False,
                              norm_ambiguous=False):
    return round(1 - _run(first, second, _checked(scaling), norm_case, norm_utf8, norm_ambiguous), decimals)
