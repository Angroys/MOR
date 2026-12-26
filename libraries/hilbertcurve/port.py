"""hilbertcurve in Blood: distances along a Hilbert curve and points in space."""
import array

import mor_ffi

_lib = mor_ffi.Library("hilbertcurve")
_points = _lib.scalar("hilbertcurve_points", "u64 u64 [u64] mut[u64]")
_distances = _lib.scalar("hilbertcurve_distances", "u64 u64 mut[u64] mut[u64]")
_view = mor_ffi.view


class HilbertCurve:
    def __init__(self, p, n, n_procs=0):
        for name, value in (("p", p), ("n", n), ("n_procs", n_procs)):
            if value % 1 != 0:
                raise TypeError(f"{name} is not an integer and can not be converted")
        self.p, self.n, self.n_procs = int(p), int(n), int(n_procs)
        if self.p <= 0:
            raise ValueError(f"p must be > 0 (got p={p} as input)")
        if self.n <= 0:
            raise ValueError(f"n must be > 0 (got n={n} as input)")
        if self.n_procs < -1:
            raise ValueError(f"n_procs must be >= -1 (got n_procs={n_procs} as input)")
        if self.n_procs:
            raise mor_ffi.Unsupported("only n_procs=0")
        if self.p * self.n > 64:
            raise mor_ffi.Unsupported("only curves with p * n up to 64")
        self.min_h, self.max_h = 0, 2 ** (self.p * self.n) - 1
        self.min_x, self.max_x = 0, 2 ** self.p - 1

    def _to_points(self, distances):
        n = self.n
        out = array.array("Q", bytes(8 * n * len(distances)))
        if distances:
            _points(self.p, n, *_view(distances), *_view(out))
        flat = out.tolist()
        return [flat[i:i + n] for i in range(0, len(flat), n)]

    def _to_distances(self, flat, count):
        out = array.array("Q", bytes(8 * count))
        if count:
            _distances(self.p, self.n, *_view(flat), *_view(out))
        return out.tolist()

    def point_from_distance(self, distance):
        distance = int(distance)
        if not 0 <= distance <= self.max_h:
            raise mor_ffi.Unsupported("a distance outside the curve")
        return self._to_points(array.array("Q", (distance,)))[0]

    def distance_from_point(self, point):
        point = [int(v) for v in point]
        if len(point) != self.n or min(point) < 0 or max(point) > self.max_x:
            raise mor_ffi.Unsupported("a point outside the curve")
        return self._to_distances(array.array("Q", point), 1)[0]

    def points_from_distances(self, distances, match_type=False):
        if type(distances).__module__ == "numpy":
            raise mor_ffi.Unsupported("NumPy arrays")
        for i, d in enumerate(distances):
            if d % 1 != 0:
                raise TypeError(f"found distances[{i}]={d}, which can not be converted to int")
            if not 0 <= d <= self.max_h:
                raise ValueError(f"found distances[{i}]={d}, which is not between 0 and {self.max_h}")
        points = self._to_points(array.array("Q", map(int, distances)))
        if match_type:
            kind = type(distances)
            points = kind([kind(v) for v in points])
        return points

    def distances_from_points(self, points, match_type=False):
        if type(points).__module__ == "numpy":
            raise mor_ffi.Unsupported("NumPy arrays")
        flat, top = array.array("Q"), self.max_x
        for i, point in enumerate(points):
            if len(point) != self.n:
                raise ValueError(f"all points must have length n={self.n} but found points[{i}]={point}")
            for v in point:
                if v > top or v < 0:
                    raise ValueError(f"coordinates must be between 0 and {top} but found points[{i}]={point}")
                if v % 1 != 0:
                    raise TypeError(f"found points[{i}]={point}, which can not be converted to int")
            flat.extend(map(int, point))
        distances = self._to_distances(flat, len(points))
        return type(points)(distances) if match_type else distances

    def __str__(self):
        return f"HilbertCruve(p={self.p}, n={self.n}, n_procs={self.n_procs})"

    __repr__ = __str__
