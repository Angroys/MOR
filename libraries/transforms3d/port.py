"""transforms3d in Blood: conversions between Euler angles, matrices, quaternions and axis with angle.

The functions of the modules `euler`, `quaternions` and `axangles` are all in this one module."""
import ctypes

import mor_ffi
import numpy as np

_lib = mor_ffi.Library("transforms3d")
_euler2mat = _lib.scalar("tf3d_euler2mat", "[f64] [u8] mut[f64]")
_euler2quat = _lib.scalar("tf3d_euler2quat", "[f64] [u8] mut[f64]")
_to_euler = _lib.scalar("tf3d_to_euler", "[f64] [u8] mut[f64]")
_quat2mat = _lib.function("tf3d_quat2mat", "[f64] mut[f64]", None)
_qmult = _lib.function("tf3d_qmult", "[f64] [f64] mut[f64]", None)
_rotate = _lib.function("tf3d_rotate", "[f64] [f64] u32 mut[f64]", None)
_from_axis = _lib.scalar("tf3d_from_axis", "[f64] f64 u32 mut[f64]")
_quat2axangle = _lib.function("tf3d_quat2axangle", "[f64] f64 mut[f64]", None)
_Three, _Four, _Nine = ctypes.c_double * 3, ctypes.c_double * 4, ctypes.c_double * 9
_EPS = float(np.finfo(np.float64).eps)


def _axes(axes, lower):
    if not isinstance(axes, str):
        raise mor_ffi.Unsupported("axes must be a name such as 'sxyz'")
    return (axes.lower() if lower else axes).encode()


def _numbers(kind, values):
    values = list(values)
    if len(values) != kind._length_:
        raise ValueError(f"expected {kind._length_} numbers")
    return kind(*values)


def _array(buffer, *shape):
    a = np.frombuffer(buffer, dtype=np.float64)
    return a.reshape(shape) if shape else a


def euler2mat(ai, aj, ak, axes="sxyz"):
    name, out = _axes(axes, False), _Nine()
    if _euler2mat(_Three(ai, aj, ak), 3, name, len(name), out, 9) < 0:
        raise KeyError(axes)
    return _array(out, 3, 3)


def euler2mat_many(angles, axes="sxyz"):
    """One matrix for each row of an array with three columns. The original has no such function."""
    angles = np.ascontiguousarray(angles, dtype=np.float64)
    if angles.ndim != 2 or angles.shape[1] != 3:
        raise ValueError("angles must have three columns")
    name, out = _axes(axes, False), np.empty((len(angles), 3, 3))
    if _euler2mat(*mor_ffi.view(angles), name, len(name), *mor_ffi.view(out)) < 0:
        raise KeyError(axes)
    return out


def _euler(values, axes):
    name, out = _axes(axes, True), _Three()
    if _to_euler(values, len(values), name, len(name), out, 3) < 0:
        raise KeyError(axes)
    return tuple(out)


def mat2euler(mat, axes="sxyz"):
    m = np.array(mat, dtype=np.float64)
    if m.ndim != 2 or min(m.shape) < 3:
        raise IndexError("the matrix must have at least three rows and columns")
    return _euler(_Nine(*m[:3, :3].flat), axes)


def euler2quat(ai, aj, ak, axes="sxyz"):
    name, out = _axes(axes, True), _Four()
    if _euler2quat(_Three(ai, aj, ak), 3, name, len(name), out, 4) < 0:
        raise KeyError(axes)
    return _array(out)


def quat2euler(quaternion, axes="sxyz"):
    return _euler(_numbers(_Four, quaternion), axes)


def quat2mat(q):
    out = _Nine()
    _quat2mat(_numbers(_Four, q), 4, out, 9)
    return _array(out, 3, 3)


def qmult(q1, q2):
    out = _Four()
    _qmult(_numbers(_Four, q1), 4, _numbers(_Four, q2), 4, out, 4)
    return _array(out)


def rotate_vector(v, q, is_normalized=True):
    out = _Three()
    _rotate(_numbers(_Three, v), 3, _numbers(_Four, q), 4, bool(is_normalized), out, 3)
    return _array(out)


def axangle2mat(axis, angle, is_normalized=False):
    out = _Nine()
    if _from_axis(_numbers(_Three, axis), 3, angle, bool(is_normalized), out, 9) < 0:
        raise ZeroDivisionError("the axis has no length")
    return _array(out, 3, 3)


def axangle2quat(vector, theta, is_normalized=False):
    out = _Four()
    if _from_axis(_numbers(_Three, vector), 3, theta, bool(is_normalized), out, 4) < 0:
        out[:] = [np.cos(theta / 2.0)] + [float("nan")] * 3
    return _array(out)


def quat2axangle(quat, identity_thresh=None):
    if len(quat) != 4:
        raise mor_ffi.Unsupported("only quaternions with four numbers")
    out = _Four()
    _quat2axangle(_numbers(_Four, quat), 4, _EPS * 3 if identity_thresh is None else identity_thresh, out, 4)
    a = _array(out)
    return a[:3], out[3]
