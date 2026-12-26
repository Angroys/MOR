"""pyquaternion in Blood: the class `Quaternion`."""
import ctypes
from math import pi, sqrt

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("pyquaternion")
_multiply = _lib.function("pyquat_multiply", "[f64] [f64] mut[f64]", None)
_unary = _lib.scalar("pyquat_unary", "u32 [f64] mut[f64]")
_power = _lib.scalar("pyquat_power", "[f64] f64 mut[f64]")
_slerp = _lib.function("pyquat_slerp", "mut[f64] mut[f64] f64 mut[f64]", None)
_axis = _lib.scalar("pyquat_axis", "f64 f64 f64 f64 mut[f64]")
_matrix = _lib.scalar("pyquat_matrix", "[f64] f64 f64 mut[f64]")
_rotate = _lib.function("pyquat_rotate", "mut[f64] [f64] mut[f64]", None)
_to_matrix = _lib.function("pyquat_to_matrix", "mut[f64] mut[f64]", None)
_all_angles = _lib.function("pyquat_angles", "mut[f64] mut[f64]", None)
_equal = _lib.function("pyquat_equal", "[f64] [f64]")
_Four = ctypes.c_double * 4
_Three = ctypes.c_double * 3


def _numbers(seq, n):
    if seq is None or len(seq) == 0:
        return [0.0] * n
    if len(seq) != n:
        raise ValueError(f"Unexpected number of elements in sequence. Got: {len(seq)}, Expected: {n}.")
    return [float(e) for e in seq]


def _new(cls, s):
    q = object.__new__(cls)
    q._s = s
    return q


class Quaternion:
    __slots__ = ("_s",)

    def __init__(self, *args, **kwargs):
        if len(args) == 1:
            a = args[0]
            if isinstance(a, Quaternion):
                self._s = _Four(*a._s)
                return
            if a is None:
                raise TypeError("Object cannot be initialised from None")
            try:
                self._s = _Four(float(a))
            except TypeError:
                self._s = _Four(*_numbers(a, 4))
        elif args:
            self._s = _Four(*_numbers(args, 4))
        elif not kwargs:
            self._s = _Four(1.0)
        elif "scalar" in kwargs or "vector" in kwargs:
            self._s = _Four(float(kwargs.get("scalar") or 0.0), *_numbers(kwargs.get("vector", ()), 3))
        elif "real" in kwargs or "imaginary" in kwargs:
            self._s = _Four(float(kwargs.get("real") or 0.0), *_numbers(kwargs.get("imaginary", ()), 3))
        elif "axis" in kwargs:
            degrees = kwargs.get("degrees")
            angle = kwargs.get("radians") or (degrees is not None and float(degrees) / 180.0 * pi) \
                or kwargs.get("angle") or 0.0
            self._s = _Four()
            if _axis(*_numbers(kwargs["axis"], 3), angle, self._s, 4) < 0:
                raise ZeroDivisionError("Provided rotation axis has no length")
        elif "radians" in kwargs or "degrees" in kwargs or "angle" in kwargs:
            raise ValueError("A valid rotation 'axis' parameter must be provided to describe a meaningful rotation.")
        elif "array" in kwargs:
            self._s = _Four(*_numbers(kwargs["array"], 4))
        elif "matrix" in kwargs:
            m = kwargs["matrix"]
            if m.shape == (4, 4):
                m = m[:3, :3]
            elif m.shape != (3, 3):
                raise ValueError("Invalid matrix shape: Input must be a 3x3 or 4x4 numpy array or matrix")
            if m.dtype.kind not in "fiu":
                raise mor_ffi.Unsupported(f"a matrix of type {m.dtype}")
            m = np.ascontiguousarray(m, dtype=np.float64)
            self._s = _Four()
            if _matrix(*mor_ffi.view(m), kwargs.get("rtol", 1e-05), kwargs.get("atol", 1e-08), self._s, 4) < 0:
                raise ValueError("Matrix must be special orthogonal")
        else:
            raise mor_ffi.Unsupported(f"the arguments {sorted(kwargs)}")

    q = property(lambda self: np.array(self._s))
    elements = q
    w = scalar = real = property(lambda self: self._s[0])
    x = property(lambda self: self._s[1])
    y = property(lambda self: self._s[2])
    z = property(lambda self: self._s[3])
    vector = imaginary = property(lambda self: np.array(self._s[1:]))

    def __getitem__(self, index):
        return self._s[int(index)]

    def __setitem__(self, index, value):
        self._s[int(index)] = float(value)

    def __repr__(self):
        return "Quaternion({!r}, {!r}, {!r}, {!r})".format(*self._s)

    def __str__(self):
        return "{:.3f} {:+.3f}i {:+.3f}j {:+.3f}k".format(*self._s)

    def __hash__(self):
        return hash(tuple(self._s))

    def __float__(self):
        return self._s[0]

    def __int__(self):
        return int(self._s[0])

    def __copy__(self):
        return _new(self.__class__, _Four(*self._s))

    def __deepcopy__(self, memo):
        return self.__copy__()

    def __eq__(self, other):
        if not isinstance(other, Quaternion):
            other = Quaternion(other)
        return _equal(self._s, 4, other._s, 4) == 1

    def __bool__(self):
        return not self == Quaternion(0.0)

    def __neg__(self):
        w, x, y, z = self._s
        return _new(self.__class__, _Four(-w, -x, -y, -z))

    def __add__(self, other):
        if not isinstance(other, Quaternion):
            other = Quaternion(other)
        return _new(self.__class__, _Four(*[a + b for a, b in zip(self._s, other._s)]))

    __radd__ = __add__

    def __sub__(self, other):
        return self + (-(other if isinstance(other, Quaternion) else Quaternion(other)))

    def __rsub__(self, other):
        return -(self - other)

    def __mul__(self, other):
        if not isinstance(other, Quaternion):
            other = Quaternion(other)
        out = _Four()
        _multiply(self._s, 4, other._s, 4, out, 4)
        return _new(self.__class__, out)

    def __rmul__(self, other):
        return self.__class__(other) * self

    def __truediv__(self, other):
        if not isinstance(other, Quaternion):
            other = Quaternion(other)
        if not other:
            raise ZeroDivisionError("Quaternion divisor must be non-zero")
        return self * other.inverse

    def __rtruediv__(self, other):
        return self.__class__(other) * self.inverse

    def __pow__(self, exponent):
        out = _Four()
        if _power(self._s, 4, float(exponent), out, 4) < 0:
            raise TypeError("a negative number to a broken power is complex")
        return _new(Quaternion, out)

    def __matmul__(self, other):
        if not isinstance(other, Quaternion):
            other = Quaternion(other)
        return sum(a * b for a, b in zip(self._s, other._s))

    def _one(self, kind):
        out = _Four()
        if _unary(kind, self._s, 4, out, 4) < 0:
            raise ZeroDivisionError("a zero quaternion (0 + 0i + 0j + 0k) cannot be inverted")
        return _new(self.__class__, out)

    @property
    def conjugate(self):
        w, x, y, z = self._s
        return _new(self.__class__, _Four(w, -x, -y, -z))

    inverse = property(lambda self: self._one(0))
    unit = normalised = property(lambda self: self._one(1))

    @property
    def norm(self):
        w, x, y, z = self._s
        return sqrt(w * w + x * x + y * y + z * z)

    magnitude = norm

    def __abs__(self):
        return self.norm

    def is_unit(self, tolerance=1e-14):
        return abs(1.0 - self @ self) < tolerance

    def rotate(self, vector):
        if isinstance(vector, Quaternion):
            self._s = self._one(1)._s
            return self * vector * self.conjugate
        out = _Three()
        _rotate(self._s, 4, _Three(*_numbers(vector, 3)), 3, out, 3)
        return list(out) if isinstance(vector, list) else tuple(out) if isinstance(vector, tuple) else np.array(out)

    def rotate_many(self, points):
        """Turns all rows of an array with three columns. The original has no such function."""
        points = np.ascontiguousarray(points, dtype=np.float64)
        if points.ndim != 2 or points.shape[1] != 3:
            raise ValueError("points must have three columns")
        out = np.empty(points.shape)
        _rotate(self._s, 4, *mor_ffi.view(points), *mor_ffi.view(out))
        return out

    @classmethod
    def exp(cls, q):
        return _new(Quaternion, q._one(2)._s)

    @classmethod
    def log(cls, q):
        return _new(Quaternion, q._one(3)._s)

    @classmethod
    def slerp(cls, q0, q1, amount=0.5):
        out = _Four()
        _slerp(q0._s, 4, q1._s, 4, amount, out, 4)
        return _new(Quaternion, out)

    @classmethod
    def intermediates(cls, q0, q1, n, include_endpoints=False):
        step = 1.0 / (n + 1)
        for i in range(0, n + 2) if include_endpoints else range(1, n + 1):
            yield cls.slerp(q0, q1, i * step)

    @classmethod
    def absolute_distance(cls, q0, q1):
        return min((q0 + q1).norm, (q0 - q1).norm)

    @property
    def rotation_matrix(self):
        out = np.empty((3, 3))
        _to_matrix(self._s, 4, *mor_ffi.view(out))
        return out

    @property
    def transformation_matrix(self):
        out = np.eye(4)
        out[:3, :3] = self.rotation_matrix
        return out

    def _angles(self):
        out = (ctypes.c_double * 7)()
        _all_angles(self._s, 4, out, 7)
        return out

    yaw_pitch_roll = property(lambda self: tuple(self._angles()[:3]))
    angle = radians = property(lambda self: self._angles()[3])
    degrees = property(lambda self: self._angles()[3] / pi * 180.0)

    def get_axis(self, undefined=np.zeros(3)):
        v = self._angles()[4:]
        return np.array(v) if any(v) else undefined

    axis = property(get_axis)
