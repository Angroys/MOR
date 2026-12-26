"""pyphonetics in Blood: the six algorithms as classes, as in the original."""
import mor_ffi

_lib = mor_ffi.Library("pyphonetics")
_code = _lib.bytes_out("pyphonetics_code", "[u8] u32")
_compare = _lib.scalar("pyphonetics_compare", "[u8] [u8] u32 u32")
_METRICS = {"levenshtein": 0, "hamming": 1}


def _ascii(word):
    if not isinstance(word, str):
        raise ValueError("Expected a unicode string!")
    if not word:
        raise ValueError("The given string is empty.")
    if not word.isascii():
        raise mor_ffi.Unsupported("only ASCII words are covered")
    return word.encode()


class PhoneticAlgorithm:
    _kind = None

    def phonetics(self, word):
        return _code(_ascii(word), self._kind).decode()

    def _both(self, word1, word2, what):
        a, b = _ascii(word1), _ascii(word2)
        r = _compare(a, len(a), b, len(b), self._kind, what)
        if r < 0:
            mor_ffi.refuse("pyphonetics_compare", r)
        return r

    def sounds_like(self, word1, word2):
        return self._both(word1, word2, 2) == 1

    def distance(self, word1, word2, metric="levenshtein"):
        if metric not in _METRICS:
            raise ValueError("Distance metric not supported! Choose from levenshtein, hamming.")
        return self._both(word1, word2, _METRICS[metric])


class Soundex(PhoneticAlgorithm):
    _kind = 0


class Metaphone(PhoneticAlgorithm):
    _kind = 1


class MatchingRatingApproach(PhoneticAlgorithm):
    _kind = 2


class FuzzySoundex(PhoneticAlgorithm):
    _kind = 3


class Lein(PhoneticAlgorithm):
    _kind = 4


class RefinedSoundex(PhoneticAlgorithm):
    _kind = 5
