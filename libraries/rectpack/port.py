"""rectpack in Blood: `newPacker` for packing all rectangles at once."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("rectpack")
_pack = _lib.scalar("rectpack_pack", "[f64] [f64] u64 u64 u64 bool mut[f64] mut[f64]")
_view = mor_ffi.view


class _Choice:
    def __init__(self, name, code):
        self.name, self.code = name, code

    def __repr__(self):
        return self.name


MaxRects, MaxRectsBl, MaxRectsBssf, MaxRectsBaf, MaxRectsBlsf = _ALGOS = [
    _Choice(n, i) for i, n in enumerate(("MaxRects", "MaxRectsBl", "MaxRectsBssf", "MaxRectsBaf", "MaxRectsBlsf"))]
SORT_NONE, SORT_AREA, SORT_PERI, SORT_DIFF, SORT_SSIDE, SORT_LSIDE, SORT_RATIO = _SORTS = [
    _Choice(n, i) for i, n in enumerate(("SORT_NONE", "SORT_AREA", "SORT_PERI", "SORT_DIFF", "SORT_SSIDE", "SORT_LSIDE",
                                         "SORT_RATIO"))]


class PackingMode:
    Online, Offline = 0, 1


class PackingBin:
    BNF, BFF, BBF, Global = 0, 1, 2, 3


def _size(v):
    if not isinstance(v, (int, float)):
        raise mor_ffi.Unsupported("only sizes of type int and float")
    if not 0 < v <= 67108864:
        raise mor_ffi.Unsupported("only sizes above 0 and up to 2**26")
    return v


class Packer:
    def __init__(self, bin_algo, pack_algo, sort_algo, rotation):
        self._options = bin_algo, pack_algo.code, sort_algo.code, bool(rotation)
        self._rects, self._bins, self._whole = [], [], True
        self._placed, self._used = [], []

    def add_bin(self, width, height, count=1, **kwargs):
        if kwargs:
            raise mor_ffi.Unsupported(f"options for a bin: {', '.join(kwargs)}")
        if count != count:
            raise mor_ffi.Unsupported("a count that is not a number")
        self._bins.append((_size(width), _size(height), count))

    def add_rect(self, width, height, rid=None):
        self._rects.append((_size(width), _size(height), rid))

    def pack(self):
        self._placed, self._used = [], []
        rects, stock = self._rects, self._bins
        if not rects or not stock:
            return
        sizes = array.array("d", [v for r in rects for v in r[:2]])
        kinds = array.array("d", [v for b in stock for v in b])
        out, used = array.array("d", bytes(48 * len(rects))), array.array("d", bytes(16 * len(rects)))
        n = _pack(*_view(sizes), *_view(kinds), *self._options, *_view(out), *_view(used))
        n, bins = n & 0xffffffff, n >> 32
        if bins > len(rects):
            raise mor_ffi.Unsupported("more bins than rectangles")
        if all(isinstance(v, int) for r in rects for v in r[:2]) and all(isinstance(v, int) for b in stock for v in b[:2]):
            numbers = list(map(int, out[:6 * n]))
            sides = list(map(int, used[:2 * bins]))
        else:
            numbers, sides = out[:6 * n].tolist(), used[:2 * bins].tolist()
        for i in range(0, 6 * n, 6):
            b, x, y, w, h, item = numbers[i:i + 6]
            self._placed.append((int(b), x, y, w, h, rects[int(item)][2]))
        self._used = list(zip(sides[::2], sides[1::2]))

    def rect_list(self):
        return list(self._placed)

    def bin_list(self):
        return list(self._used)

    def __len__(self):
        return len(self._used)


def newPacker(mode=PackingMode.Offline, bin_algo=PackingBin.BBF, pack_algo=MaxRectsBssf, sort_algo=SORT_AREA, rotation=True):
    if mode not in (0, 1):
        raise AttributeError("Unknown packing mode.")
    if bin_algo not in (0, 1, 2, 3):
        raise AttributeError("Unsupported bin selection heuristic")
    if mode == PackingMode.Online or bin_algo == PackingBin.Global:
        raise mor_ffi.Unsupported("only offline packing with BNF, BFF or BBF")
    sort_algo = sort_algo or SORT_NONE
    if pack_algo not in _ALGOS or sort_algo not in _SORTS:
        raise mor_ffi.Unsupported("only the MaxRects methods and the built-in orders")
    return Packer(bin_algo, pack_algo, sort_algo, rotation)
