"""textdistance in Blood: the token, sequence and alignment algorithms for two texts.

Each algorithm has the methods of the original: call it, or use `distance`, `similarity`, `normalized_distance` and
`normalized_similarity`.
"""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("textdistance")
_shared = _lib.scalar("textdistance_shared", "[u32] [u32]")
_blocks = _lib.scalar("textdistance_blocks", "[u32] [u32]")
_longest = _lib.scalar("textdistance_longest", "[u32] [u32] u32 mut[u32]")
_align = _lib.scalar("textdistance_align", "[u32] [u32] u32 f64 f64", "f64")


def _pair(a, b):
    x, y = a.encode("utf-32-le", "surrogatepass"), b.encode("utf-32-le", "surrogatepass")
    return x, len(a), y, len(b)


def _two(sequences):
    if len(sequences) != 2 or not all(isinstance(s, str) for s in sequences):
        raise mor_ffi.Unsupported("only two texts are covered")
    return sequences


class _Base:
    def __init__(self, qval=1, external=True, **options):
        if qval != 1 or options:
            raise mor_ffi.Unsupported("only single characters without other options are covered")

    def __call__(self, *sequences):
        return self._call(*_two(sequences))

    def maximum(self, *sequences):
        return max(map(len, sequences))

    def distance(self, *sequences):
        return self.maximum(*sequences) - self.similarity(*sequences)

    def similarity(self, *sequences):
        return self(*sequences)

    def normalized_distance(self, *sequences):
        maximum = self.maximum(*sequences)
        return self.distance(*sequences) / maximum if maximum else 0

    def normalized_similarity(self, *sequences):
        return 1 - self.normalized_distance(*sequences)


class _Ratio(_Base):
    """1 for equal texts, 0 if one is empty."""

    def maximum(self, *sequences):
        return 1

    def _call(self, a, b):
        if a == b:
            return 1
        if not a or not b:
            return 0
        return self._ratio(a, b)


class Jaccard(_Ratio):
    def _ratio(self, a, b):
        n = _shared(*_pair(a, b))
        return n / (len(a) + len(b) - n)


class Sorensen(_Ratio):
    def _ratio(self, a, b):
        return 2.0 * _shared(*_pair(a, b)) / (len(a) + len(b))


class Overlap(_Ratio):
    def _ratio(self, a, b):
        return _shared(*_pair(a, b)) / min(len(a), len(b))


class Cosine(_Ratio):
    def _ratio(self, a, b):
        return _shared(*_pair(a, b)) / pow(len(a) * len(b), 0.5)


class RatcliffObershelp(_Ratio):
    def _ratio(self, a, b):
        return 2 * _blocks(*_pair(a, b)) / (len(a) + len(b))


class Bag(_Base):
    def _call(self, a, b):
        return max(len(a), len(b)) - _shared(*_pair(a, b))

    def distance(self, *sequences):
        return self(*sequences)

    def similarity(self, *sequences):
        return self.maximum(*sequences) - self.distance(*sequences)


class LCSSeq(_Base):
    _what = 0

    def _call(self, a, b):
        size = min(len(a), len(b))
        out = (ctypes.c_uint32 * size)()
        n = _longest(*_pair(a, b), self._what, out, size)
        return ctypes.string_at(out, 4 * n).decode("utf-32-le", "surrogatepass")

    def similarity(self, *sequences):
        return len(self(*sequences))


class LCSStr(LCSSeq):
    _what = 1


class NeedlemanWunsch(_Base):
    def __init__(self, gap_cost=1.0, qval=1, external=True, **options):
        super().__init__(qval, external, **options)
        self.gap_cost = gap_cost

    def _call(self, a, b):
        return _align(*_pair(a, b), 0, self.gap_cost, 0.0)

    def minimum(self, *sequences):
        return -max(map(len, sequences)) * self.gap_cost

    def distance(self, *sequences):
        return -1 * self.similarity(*sequences)

    def normalized_distance(self, *sequences):
        minimum, maximum = self.minimum(*sequences), self.maximum(*sequences)
        return (self.distance(*sequences) - minimum) / (maximum - minimum) if maximum else 0

    def normalized_similarity(self, *sequences):
        minimum, maximum = self.minimum(*sequences), self.maximum(*sequences)
        return (self.similarity(*sequences) - minimum) / (maximum * 2) if maximum else 1


class Gotoh(NeedlemanWunsch):
    def __init__(self, gap_open=1, gap_ext=0.4, qval=1, external=True, **options):
        super().__init__(1.0, qval, external, **options)
        self.gap_open, self.gap_ext = gap_open, gap_ext

    def _call(self, a, b):
        if not a and not b:
            return 0.0
        if not a or not b:
            raise IndexError("the original fails if only one text is empty")
        return _align(*_pair(a, b), 2, self.gap_open, self.gap_ext)

    def minimum(self, *sequences):
        return -min(map(len, sequences))

    def maximum(self, *sequences):
        return min(map(len, sequences))


class SmithWaterman(_Base):
    def __init__(self, gap_cost=1.0, qval=1, external=True, **options):
        super().__init__(qval, external, **options)
        self.gap_cost = gap_cost

    def maximum(self, *sequences):
        return min(map(len, sequences))

    def _call(self, a, b):
        if a == b:
            return len(a)
        if not a or not b:
            return 0
        return _align(*_pair(a, b), 1, self.gap_cost, 0.0)


jaccard = Jaccard()
sorensen = sorensen_dice = dice = Sorensen()
overlap = Overlap()
cosine = Cosine()
bag = Bag()
lcsseq = LCSSeq()
lcsstr = LCSStr()
ratcliff_obershelp = RatcliffObershelp()
needleman_wunsch = NeedlemanWunsch()
smith_waterman = SmithWaterman()
gotoh = Gotoh()
