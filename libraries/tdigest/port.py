"""tdigest in Blood: `TDigest`. It uses the numbers of Python's random module in the same way as the original."""
import array
import random

import mor_ffi

_lib = mor_ffi.Library("tdigest")
_update = _lib.scalar("tdigest_update", "mut[f64] mut[u32] f64 f64 f64 f64 i64")
_batch = _lib.scalar("tdigest_batch", "[f64] f64 mut[f64] mut[u32] mut[f64] f64 f64 mut[u32]")
_rebuild = _lib.scalar("tdigest_rebuild", "[f64] [f64] mut[f64] mut[u32] mut[f64] f64 f64 mut[u32]")
_centroids = _lib.scalar("tdigest_centroids", "[f64] [u32] mut[f64]")
_percentile = _lib.scalar("tdigest_percentile", "[f64] [u32] f64 f64", "f64")
_cdf = _lib.scalar("tdigest_cdf", "[f64] [u32] f64 f64", "f64")
_trimmed_mean = _lib.scalar("tdigest_trimmed_mean", "[f64] [u32] f64 f64 f64 mut[f64]")
_view = mor_ffi.view
_ALONE = (0,)


def _known(x):
    """Finite int and float only. NumPy's float64 is a float too."""
    if isinstance(x, (int, float)):
        y = float(x)
        if y == x and y - y == 0:
            return y
    raise mor_ffi.Unsupported("only finite int and float values below 2**53")


def _numbers(values):
    if getattr(values, "ndim", 0) == 1 and values.dtype == "float64":
        numbers = array.array("d", values.tobytes())
    else:
        values = list(values)
        if any(t is not int and not issubclass(t, float) for t in set(map(type, values))):
            raise mor_ffi.Unsupported("values that are not int or float")
        numbers = array.array("d", values)
        if numbers.tolist() != values:
            raise mor_ffi.Unsupported("whole numbers that a float can not hold")
    total = sum(numbers)
    if total - total != 0:
        for x in numbers:
            _known(x)
    return numbers


class _Dice:
    """The state of Python's generator as an array, put back afterwards."""

    def __enter__(self):
        self.version, state, self.gauss = random.getstate()
        self.state = array.array("I", state)
        return _view(self.state)

    def __exit__(self, kind, *_):
        if kind is None:
            random.setstate((self.version, tuple(self.state), self.gauss))


class TDigest:
    def __init__(self, delta=0.01, K=25):
        self.n = 0
        self.delta = delta
        self.K = K
        self._clear()

    def _clear(self):
        self._room = 0
        self._values = array.array("d")
        self._links = array.array("I", bytes(24))

    def _limit(self):
        delta, k = self.delta, self.K
        if not (isinstance(delta, (int, float)) and isinstance(k, (int, float)) and delta > 0 and k > 0):
            raise mor_ffi.Unsupported("delta and K must be numbers above 0")
        return k / delta

    def _reserve(self, more, limit):
        """Makes room for `more` centroids, but there are never many more than the limit."""
        size = self._links[3]
        need = size + more
        if need > limit + 2:
            need = max(int(limit) + 2, size + 1)
        if need > self._room:
            self._room = need = need * 3 // 2 + 8
            for name in ("_values", "_links"):
                old = getattr(self, name)
                new = old + array.array(old.typecode, bytes(old.itemsize * (3 * (need + 2) - len(old))))
                setattr(self, name, new)
            self._tree = *_view(self._values), *_view(self._links)

    def _sorted(self):
        """The means and the counts in one array, and how many there are."""
        n = self._links[3]
        out = array.array("d", bytes(16 * n))
        if n:
            _centroids(*self._tree, *_view(out))
        return out, n

    def _fill(self, means, counts):
        """Puts centroids into this empty digest, in random order. Returns the sum of the counts."""
        limit = self._limit()
        self._reserve(len(means), limit)
        n = array.array("d", [0.0])
        with _Dice() as state:
            code = _rebuild(*_view(means), *_view(counts), *self._tree, *_view(n), self.delta, limit, *state)
            if code < 0:
                mor_ffi.refuse("tdigest_rebuild", code)
        return n[0]

    def __add__(self, other_digest):
        new = TDigest(self.delta, self.K)
        (a, n), (b, m) = self._sorted(), other_digest._sorted()
        if n + m:
            new.n = new._fill(a[:n] + b[:m], a[n:] + b[m:])
        return new

    def __len__(self):
        return self._links[3]

    def __repr__(self):
        return f"<T-Digest: n={int(self.n)}, centroids={len(self)}>"

    def __iter__(self):
        return iter(self.centroids_to_list())

    def update(self, x, w=1):
        x, weight = _known(x), _known(w)
        if weight < 0:
            raise mor_ffi.Unsupported("weights below 0")
        limit = self._limit()
        self.n += w
        links = self._links
        if links[3] + 1 >= self._room:
            self._reserve(1, limit)
            links = self._links
        first = not links[3]
        code = _update(*self._tree, self.n, self.delta, x, weight, -1)
        if code == -3:
            code = _update(*self._tree, self.n, self.delta, x, weight, random.choice(range(2)))
        for _ in range(code - 1):
            random.choice(_ALONE)
        if links[3] > limit and not first:
            self.compress()

    def batch_update(self, values, w=1):
        numbers = _numbers(values)
        if not numbers:
            return self.compress()
        weight, limit = _known(w), self._limit()
        if weight < 0:
            raise mor_ffi.Unsupported("weights below 0")
        self._reserve(len(numbers), limit)
        n = array.array("d", [self.n])
        with _Dice() as state:
            code = _batch(*_view(numbers), weight, *self._tree, *_view(n), self.delta, limit, *state)
            if code < 0:
                mor_ffi.refuse("tdigest_batch", code)
        self.n = int(n[0]) if isinstance(self.n, int) and isinstance(w, int) else n[0]

    def compress(self):
        centroids, n = self._sorted()
        if n:
            self._clear()
            self._fill(centroids[:n], centroids[n:])

    def percentile(self, p):
        if not 0 <= p <= 100:
            raise ValueError("p must be between 0 and 100, inclusive.")
        if not self._links[3]:
            raise ValueError("Tree is empty")
        return _percentile(*self._tree, self.n, float(p))

    def cdf(self, x):
        if self._links[3] < 2:
            return int(x >= self._sorted()[0][0]) if self._links[3] else 1
        r = _cdf(*self._tree, self.n, float(x))
        return 1 if r == 2 else r

    def trimmed_mean(self, p1, p2):
        if not p1 < p2:
            raise ValueError("p1 must be between 0 and 100 and less than p2.")
        if not self._links[3]:
            return 0
        out = array.array("d", [0.0])
        return out[0] if _trimmed_mean(*self._tree, self.n, p1, p2, *_view(out)) == 1 else 0

    def centroids_to_list(self):
        out, n = self._sorted()
        return [{"m": m, "c": c} for m, c in zip(out[:n], out[n:])]

    def to_dict(self):
        return {"n": self.n, "delta": self.delta, "K": self.K, "centroids": self.centroids_to_list()}

    def update_from_dict(self, dict_values):
        self.delta = dict_values.get("delta", self.delta)
        self.K = dict_values.get("K", self.K)
        self.update_centroids_from_list(dict_values["centroids"])
        return self

    def update_centroids_from_list(self, list_values):
        for value in list_values:
            self.update(value["m"], value["c"])
        return self
