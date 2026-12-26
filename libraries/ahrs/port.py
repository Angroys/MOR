"""ahrs in Blood: the filter `Madgwick`."""
import mor_ffi
import numpy as np

_lib = mor_ffi.Library("ahrs")
_run = _lib.function("ahrs_madgwick", "[f64] [f64] [f64] [f64] f64 f64 mut[f64]", None)
_step = _lib.function("ahrs_madgwick_step", "[f64] [f64] [f64] [f64] f64 f64 f64 mut[f64]", None)
_view = mor_ffi.view
_EMPTY = np.empty(0)


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"Value '{name}' must be int or float.")
    if value <= 0.0:
        raise ValueError(f"Value '{name}' must be a non-zero number.")


def _numeric(item, name):
    if not isinstance(item, (list, tuple, np.ndarray)):
        raise TypeError(f"{name} must be given as an array.")
    a = np.array(item)
    if a.dtype not in (np.dtype(int), np.dtype(float)):
        raise TypeError(f"{name} must have numerical values.")
    return a


def _samples(item, name):
    a = _numeric(item, name)
    if a.ndim != 2 or a.shape[1] != 3 or a.dtype != np.float64:
        raise mor_ffi.Unsupported(f"{name} must be a float array with three columns")
    if not len(a):
        raise IndexError(f"{name} is empty")
    return np.ascontiguousarray(a)


def _vector(item, name):
    a = _numeric(item, name)
    if a.shape != (3,):
        raise mor_ffi.Unsupported(f"{name} must have three numbers")
    return a.astype(np.float64)


def _quaternion(q):
    q = _numeric(q, "q").astype(np.float64)
    if q.shape not in ((3,), (4,)):
        raise ValueError(f"Expected `q` to have shape (4,) or (3,), got {q.shape}.")
    if len(q) == 3:
        q = np.array([0.0, *q])
    if not q.any():
        raise ValueError("Quaternion cannot be a zero vector.")
    return q


class Madgwick:
    def __init__(self, gyr=None, acc=None, mag=None, **kwargs):
        self.gyr, self.acc, self.mag = gyr, acc, mag
        self.frequency = kwargs.get("frequency", 100.0)
        self.Dt = kwargs.get("Dt", 1.0 / self.frequency if self.frequency else 0.01)
        self.q0 = kwargs.get("q0")
        self.gain_imu = kwargs.get("gain_imu", 0.033)
        self.gain_marg = kwargs.get("gain_marg", 0.041)
        self.gain = kwargs.get("beta")
        if self.gain is None:
            self.gain = kwargs.get("gain", self.gain_imu if mag is None else self.gain_marg)
        for name in ("frequency", "Dt", "gain", "gain_imu", "gain_marg"):
            _positive(getattr(self, name), name)
        if self.q0 is not None:
            q = _quaternion(self.q0)
            self.q0 = q / np.linalg.norm(q)
        if acc is not None and gyr is not None:
            self.Q = self._compute_all()

    def _compute_all(self):
        self.gyr, self.acc = _samples(self.gyr, "gyr"), _samples(self.acc, "acc")
        mag, first = _EMPTY, _EMPTY
        if self.mag is not None:
            mag = self.mag = _samples(self.mag, "mag")
        elif self.q0 is not None:
            first = self.q0
        if self.acc.shape != self.gyr.shape or (self.mag is not None and mag.shape != self.gyr.shape):
            raise ValueError("gyr, acc and mag are not the same size")
        out = np.empty((len(self.gyr), 4))
        _run(*_view(self.gyr), *_view(self.acc), *_view(mag), *_view(first), self.gain, self.Dt, *_view(out))
        return out

    def _update(self, q, gyr, acc, mag, dt):
        q, gyr, acc, out = _quaternion(q), _vector(gyr, "gyr"), _vector(acc, "acc"), np.empty(4)
        _step(*_view(q), *_view(gyr), *_view(acc), *_view(mag), self.gain, self.Dt if dt is None else dt, self.Dt,
              *_view(out))
        return out

    def updateIMU(self, q, gyr, acc, dt=None):
        return self._update(q, gyr, acc, _EMPTY, dt)

    def updateMARG(self, q, gyr, acc, mag, dt=None):
        return self._update(q, gyr, acc, _vector(mag, "mag"), dt)
