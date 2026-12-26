"""svg.path in Blood: `parse_path`, `Path` and its segments."""
import array
import ctypes
from collections.abc import MutableSequence

import mor_ffi

_lib = mor_ffi.Library("svg.path")
_parse = _lib.function("svg_path_parse", "[u8] mut[f64]")
_check = _lib.scalar("svg_path_check", "[f64]")
_lengths = _lib.scalar("svg_path_lengths", "[f64] f64 i64 mut[f64] mut[f64] mut[f64]")
_point = _lib.scalar("svg_path_point", "[f64] f64 bool mut[f64]")
_position = _lib.scalar("svg_path_at", "[f64] [f64] f64 f64 bool mut[f64]")
_bounds = _lib.scalar("svg_path_bounds", "[f64] mut[f64]")
_d = _lib.function("svg_path_d", "[f64] mut[u8]")
_WIDTH = 11
_ROW = 8 * _WIDTH
ERROR = 1e-12
MIN_DEPTH = 5
_NOTHING = array.array("d")
_f64x1, _f64x2, _f64x4 = ctypes.c_double * 1, ctypes.c_double * 2, ctypes.c_double * 4


def _run(f, *args):
    n = f(*args)
    if n < 0:
        mor_ffi.refuse("svg_path", n)
    return n


class PathSegment:
    """A part of a path. It cannot be changed, unlike in the original."""

    __slots__ = ("_row",)
    _kind = None

    def _set(self, flags, start, end, c1=0j, c2=0j, rotation=0.0):
        start, end, c1, c2 = complex(start), complex(end), complex(c1), complex(c2)
        row = array.array("d", (self._kind, flags, start.real, start.imag, end.real, end.imag, c1.real, c1.imag, c2.real, c2.imag,
                                rotation))
        _run(_check, *mor_ffi.view(row))
        object.__setattr__(self, "_row", row)

    def __setattr__(self, name, value):
        raise mor_ffi.Unsupported("a segment cannot be changed, make a new one")

    def _flag(self, bit):
        return int(self._row[1]) & bit != 0

    start = property(lambda self: complex(self._row[2], self._row[3]))
    end = property(lambda self: complex(self._row[4], self._row[5]))
    relative = property(lambda self: self._flag(1))

    def _key(self):
        r = self._row
        return (r[2:11], int(r[1]) & 48)

    def __eq__(self, other):
        return self._key() == other._key() if type(other) is type(self) else NotImplemented

    __hash__ = None

    def point(self, pos):
        return _segment_point(self._row, pos, False)

    def tangent(self, pos):
        return _segment_point(self._row, pos, True)

    def length(self, error=ERROR, min_depth=MIN_DEPTH):
        return _measure(self._row, error, min_depth)[0]

    def boundingbox(self):
        out = _f64x4()
        _run(_bounds, *mor_ffi.view(self._row), out, 4)
        return out[:]


def _segment_point(row, pos, tangents):
    out = _f64x2()
    _run(_point, *mor_ffi.view(row), pos, tangents, out, 2)
    return complex(out[0], out[1])


class Move(PathSegment):
    __slots__ = ()
    _kind = 0

    def __init__(self, to, relative=False):
        self._set(bool(relative), to, to)

    def __repr__(self):
        return f"Move(to={self.start})"


class Line(PathSegment):
    __slots__ = ()
    _kind = 1

    def __init__(self, start, end, relative=False, vertical=False, horizontal=False):
        self._set(bool(relative) | bool(horizontal) << 1 | bool(vertical) << 2, start, end)

    horizontal = property(lambda self: self._flag(2))
    vertical = property(lambda self: self._flag(4))

    def __repr__(self):
        return f"Line(start={self.start}, end={self.end})"


class Close(PathSegment):
    __slots__ = ()
    _kind = 2

    def __init__(self, start, end, relative=False):
        self._set(bool(relative), start, end)

    def __repr__(self):
        return f"Close(start={self.start}, end={self.end})"


class CubicBezier(PathSegment):
    __slots__ = ()
    _kind = 3

    def __init__(self, start, control1, control2, end, relative=False, smooth=False):
        self._set(bool(relative) | bool(smooth) << 3, start, end, control1, control2)

    control1 = property(lambda self: complex(self._row[6], self._row[7]))
    control2 = property(lambda self: complex(self._row[8], self._row[9]))
    smooth = property(lambda self: self._flag(8))

    def __repr__(self):
        return (f"CubicBezier(start={self.start}, control1={self.control1}, control2={self.control2}, end={self.end}, "
                f"smooth={self.smooth})")


class QuadraticBezier(PathSegment):
    __slots__ = ()
    _kind = 4

    def __init__(self, start, control, end, relative=False, smooth=False):
        self._set(bool(relative) | bool(smooth) << 3, start, end, control)

    control = property(lambda self: complex(self._row[6], self._row[7]))
    smooth = property(lambda self: self._flag(8))

    def __repr__(self):
        return f"QuadraticBezier(start={self.start}, control={self.control}, end={self.end}, smooth={self.smooth})"


class Arc(PathSegment):
    __slots__ = ()
    _kind = 5

    def __init__(self, start, radius, rotation, arc, sweep, end, relative=False):
        self._set(bool(relative) | bool(arc) << 4 | bool(sweep) << 5, start, end, radius, 0j, rotation)

    radius = property(lambda self: complex(self._row[6], self._row[7]))
    rotation = property(lambda self: self._row[10])
    arc = property(lambda self: self._flag(16))
    sweep = property(lambda self: self._flag(32))

    def __repr__(self):
        return (f"Arc(start={self.start}, radius={self.radius}, rotation={self.rotation}, arc={self.arc}, sweep={self.sweep}, "
                f"end={self.end})")


_KINDS = (Move, Line, Close, CubicBezier, QuadraticBezier, Arc)


def _segment(row):
    kind = _KINDS[int(row[0])]
    s = kind.__new__(kind)
    object.__setattr__(s, "_row", row)
    return s


def _measure(rows, error, min_depth):
    n = len(rows) // _WIDTH
    parts, ends, total = array.array("d", bytes(8 * n)), array.array("d", bytes(8 * n)), _f64x1()
    _run(_lengths, *mor_ffi.view(rows), error, min_depth, *mor_ffi.view(parts), *mor_ffi.view(ends), total, 1)
    return total[0], parts, ends


class Path(MutableSequence):
    """A sequence of path segments."""

    def __init__(self, *segments):
        self._rows = array.array("d")
        for s in segments:
            self._rows += s._row
        self._measured = None

    def __len__(self):
        return len(self._rows) // _WIDTH

    def __iter__(self):
        rows = self._rows
        return iter([_segment(rows[i:i + _WIDTH]) for i in range(0, len(rows), _WIDTH)])

    def __getitem__(self, index):
        if isinstance(index, slice):
            return Path(*list(self)[index])
        i = range(len(self))[index] * _WIDTH
        return _segment(self._rows[i:i + _WIDTH])

    def _replace(self, segments):
        self._rows = Path(*segments)._rows
        self._measured = None

    def __setitem__(self, index, value):
        segments = list(self)
        if isinstance(index, slice) != (not isinstance(value, PathSegment)):
            raise TypeError("Can only assign a PathSegment to an index and an iterable of PathSegments to a slice.")
        segments[index] = value
        self._replace(segments)

    def __delitem__(self, index):
        segments = list(self)
        del segments[index]
        self._replace(segments)

    def insert(self, index, value):
        i = range(len(self) + 1)[max(min(index, len(self)), -len(self)) if index >= 0 else max(index, -len(self)) - 1] * _WIDTH
        self._rows[i:i] = value._row
        self._measured = None

    def reverse(self):
        raise NotImplementedError

    def __repr__(self):
        return "Path(%s)" % ", ".join(map(repr, self))

    def __eq__(self, other):
        if not isinstance(other, Path):
            return NotImplemented
        return len(self) == len(other) and all(a == b for a, b in zip(self, other))

    __hash__ = None

    def _calculate(self, error=ERROR, min_depth=MIN_DEPTH):
        # Like the original, this keeps the first result until the path changes.
        if self._measured is None:
            self._measured = _measure(self._rows, error, min_depth)
        return self._measured

    @property
    def lengths(self):
        return self._calculate()[1].tolist()

    def length(self, error=ERROR, min_depth=MIN_DEPTH):
        return self._calculate(error, min_depth)[0]

    def _at(self, pos, error, tangents):
        ends, total = _NOTHING, 0.0
        if pos != 0 and pos != 1:
            total, _, ends = self._measured or self._calculate(error)
        out = _f64x2()
        n = _position(*self._rows.buffer_info(), *ends.buffer_info(), total, pos, tangents, out, 2)
        if n < 0:
            mor_ffi.refuse("svg_path_at", n)
        return complex(*out)

    def point(self, pos, error=ERROR):
        return self._at(pos, error, False)

    def tangent(self, pos, error=ERROR):
        return self._at(pos, error, True)

    def boundingbox(self):
        out = _f64x4()
        _run(_bounds, *mor_ffi.view(self._rows), out, 4)
        return out[:]

    def d(self):
        cap = 16 * len(self._rows) + 64
        out = ctypes.create_string_buffer(cap)
        n = _d(*mor_ffi.view(self._rows), out, cap)
        if n < 0:
            mor_ffi.refuse("svg_path_d", n)
        if not n:
            _lib.check()
        return out.raw[:n].decode("ascii")


def parse_path(pathdef):
    if not pathdef.isascii() and any(c > "\x7f" and c.isspace() for c in pathdef):
        raise mor_ffi.Unsupported("only ASCII spaces are covered")
    data = pathdef.encode("utf-8", "replace")
    cap = 6 * len(data) + 64
    while True:
        out = array.array("d", bytes(8 * cap))
        n = _parse(data, len(data), *mor_ffi.view(out))
        if n < 0:
            mor_ffi.refuse("svg_path_parse", n)
        if not n:
            _lib.check()
        if n <= cap:
            break
        cap = n
    path = Path()
    path._rows = out[:n]
    return path
