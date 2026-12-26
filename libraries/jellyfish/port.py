"""jellyfish in Blood, with the function names of the original."""
import mor_ffi

_lib = mor_ffi.Library("jellyfish")
_distance = _lib.scalar("jellyfish_distance", "[u32] [u32] u32")
_similarity = _lib.scalar("jellyfish_similarity", "[u32] [u32] u32", "f64")
_code = _lib.bytes_out("jellyfish_code", "[u8] u32")
_rating = _lib.scalar("jellyfish_rating", "[u8] [u8]")


def _pair(f, s1, s2, what):
    a, b = s1.encode("utf-32-le"), s2.encode("utf-32-le")
    r = f(a, len(a) // 4, b, len(b) // 4, what)
    if r == -2:
        raise mor_ffi.Unsupported("only Latin, Greek and Cyrillic letters without combining marks are covered")
    return r


def _ascii(text):
    try:
        return text.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None


def levenshtein_distance(s1, s2):
    return _pair(_distance, s1, s2, 0)


def damerau_levenshtein_distance(s1, s2):
    return _pair(_distance, s1, s2, 1)


def hamming_distance(s1, s2):
    return _pair(_distance, s1, s2, 2)


def jaro_similarity(s1, s2):
    return _pair(_similarity, s1, s2, 0)


def jaro_winkler_similarity(s1, s2, long_tolerance=False):
    return _pair(_similarity, s1, s2, 2 if long_tolerance else 1)


def soundex(s):
    return _code(_ascii(s), 0).decode()


def nysiis(s):
    return _code(_ascii(s), 1).decode()


def metaphone(s):
    return _code(_ascii(s), 2).decode()


def match_rating_codex(s):
    return _code(_ascii(s), 3).decode()


def match_rating_comparison(s1, s2):
    a, b = _ascii(s1), _ascii(s2)
    r = _rating(a, len(a), b, len(b))
    return None if r < 0 or r == 2 else r == 1  # the original also gives None for text that is not alphabetic
