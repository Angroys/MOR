"""intervaltree in Blood: a set of intervals with fast queries. It is built once and can not be changed."""
import array
from collections import namedtuple

import mor_ffi

_lib = mor_ffi.Library("intervaltree")
_build = _lib.scalar("intervaltree_build", "mut[f64] mut[f64] mut[u64] mut[f64]")
_query = _lib.scalar("intervaltree_query", "[f64] [f64] [f64] [u64] f64 f64 u64 mut[u64]")
_view = mor_ffi.view


class Interval(namedtuple("IntervalBase", ["begin", "end", "data"])):
    __slots__ = ()

    def __new__(cls, begin, end, data=None):
        return super().__new__(cls, begin, end, data)

    def __hash__(self):
        return hash((self.begin, self.end))

    def is_null(self):
        return self.begin >= self.end

    def length(self):
        return 0 if self.is_null() else self.end - self.begin


def _number(v):
    if isinstance(v, (int, float)) and -9007199254740992 < v < 9007199254740992:
        return v
    raise mor_ffi.Unsupported("only finite int and float bounds below 2**53")


class IntervalTree:
    def __init__(self, intervals=None):
        self._items = items = list(set(intervals or ()))
        for iv in items:
            if iv.is_null():
                raise ValueError(f"IntervalTree: Null Interval objects not allowed in IntervalTree: {iv}")
        n = len(items)
        begins = array.array("d", [_number(iv.begin) for iv in items])
        ends = array.array("d", [_number(iv.end) for iv in items])
        order, most = array.array("Q", bytes(8 * n)), array.array("d", bytes(8 * n))
        if n and _build(*_view(begins), *_view(ends), *_view(order), *_view(most)) < 0:
            raise mor_ffi.Unsupported("bounds that are the same as a float")
        self._arrays = begins, ends, most, order
        self._args = *_view(begins), *_view(ends), *_view(most), *_view(order)
        self._out = array.array("Q", bytes(8 * n))
        self._span = _view(self._out)

    @classmethod
    def from_tuples(cls, tups):
        return cls([Interval(*t) for t in tups])

    def _find(self, low, high, kind):
        if not self._items:
            return set()
        n = _query(*self._args, _number(low), _number(high), kind, *self._span)
        items = self._items
        return {items[i] for i in self._out[:n]}

    def at(self, p):
        return self._find(p, p, 0)

    def overlap(self, begin, end=None):
        if end is None:
            begin, end = begin.begin, begin.end
        return self._find(begin, end, 1)

    def envelop(self, begin, end=None):
        if end is None:
            begin, end = begin.begin, begin.end
        return self._find(begin, end, 2)

    def overlaps(self, begin, end=None):
        if end is None and isinstance(begin, (int, float)):
            return bool(self.at(begin))
        return bool(self.overlap(begin, end))

    def begin(self):
        return min((iv.begin for iv in self._items), default=0)

    def end(self):
        return max((iv.end for iv in self._items), default=0)

    def is_empty(self):
        return not self._items

    def __getitem__(self, index):
        if not isinstance(index, slice):
            return self.at(index)
        if index.start is None and index.stop is None:
            return set(self._items)
        return self.overlap(self.begin() if index.start is None else index.start,
                            self.end() if index.stop is None else index.stop)

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __contains__(self, item):
        return item in set(self._items)
