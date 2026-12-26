"""kdtree in Blood: `create` and the searches. The tree can not be changed later."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("kdtree")
_create = _lib.scalar("kdtree_create", "[f64] u64 u64 mut[u32]")
_nearest = _lib.scalar("kdtree_nearest", "[f64] u64 [f64] u64 mut[u64] mut[f64]")
_within = _lib.scalar("kdtree_within", "[f64] u64 [f64] f64 mut[u64]")
_range = _lib.scalar("kdtree_range", "[f64] u64 [f64] [f64] mut[u64]")
_view = mor_ffi.view


def _floats(values):
    a = array.array("d", values)
    for v in a:
        if not -9007199254740992 < v < 9007199254740992:
            raise mor_ffi.Unsupported("only finite coordinates below 2**53")
    return a


class KDNode:
    """A node, which is also the tree below it. Searches start at the root."""
    __slots__ = ("_tree", "_from", "_to", "axis")

    def __init__(self, tree, start, stop, axis):
        self._tree, self._from, self._to, self.axis = tree, start, stop, axis

    dimensions = property(lambda self: self._tree.dims)
    _at = property(lambda self: self._from + (self._to - self._from) // 2)

    @property
    def data(self):
        return self._tree.points[self._at] if self else None

    def __bool__(self):
        return self._from < self._to

    def _child(self, start, stop):
        return KDNode(self._tree, start, stop, (self.axis + 1) % self._tree.dims) if self else None

    left = property(lambda self: self._child(self._from, self._at))
    right = property(lambda self: self._child(self._at + 1, self._to))

    def __eq__(self, other):
        return self.data == (other.data if isinstance(other, KDNode) else other)

    __hash__ = object.__hash__

    def __repr__(self):
        return f"<KDNode - {self.data!r}>"

    def height(self):
        return (self._to - self._from).bit_length()

    def inorder(self):
        t = self._tree
        return (t.node(i) for i in range(self._from, self._to))

    def _root(self):
        if self._from or self._to != len(self._tree.points):
            raise mor_ffi.Unsupported("searching from a node below the root")
        return self._tree

    def _query(self, point):
        dims = self._tree.dims
        if len(point) < dims:
            raise IndexError("the point has too few dimensions")
        return _floats(point[:dims])

    def search_knn(self, point, k, dist=None):
        if k < 1:
            raise ValueError("k must be greater than 0.")
        if dist is not None:
            raise mor_ffi.Unsupported("a distance function")
        t = self._root()
        if not self:
            return []
        point, k = self._query(point), min(k, len(t.points))
        nodes, distances = array.array("Q", bytes(8 * k)), array.array("d", bytes(8 * k))
        _nearest(*_view(t.flat), t.axis, *_view(point), k, *_view(nodes), *_view(distances))
        return list(zip(map(t.node, nodes), distances))

    def search_nn(self, point, dist=None):
        if not self:
            raise ValueError("tree is empty")
        return self.search_knn(point, 1, dist)[0]

    def _collect(self, f, *args):
        out = array.array("Q", bytes(8 * 64))
        n = f(*args, *_view(out))
        if n > len(out):
            out = array.array("Q", bytes(8 * n))
            f(*args, *_view(out))
        return n if n < 0 else out[:n]

    def search_nn_dist(self, point, distance):
        t = self._root()
        if not self:
            return []
        point = self._query(point)
        return [t.points[i] for i in self._collect(_within, *_view(t.flat), t.axis, *_view(point), distance)]

    def range_search(self, top_left, bottom_right):
        t = self._root()
        if len(top_left) != len(bottom_right) or len(top_left) != t.dims:
            raise ValueError("invalid rectangle")
        low, high = _floats(top_left), _floats(bottom_right)
        found = self._collect(_range, *_view(t.flat), t.axis, *_view(low), *_view(high))
        if isinstance(found, int):
            raise ValueError("invalid rectangle")
        return [t.node(i) for i in found]


class _Tree:
    def __init__(self, points, dims, axis):
        flat = _floats([v for p in points for v in p])
        order = array.array("I", bytes(4 * len(points)))
        if points:
            _create(*_view(flat), dims, axis, *_view(order))
        self.points, self.dims, self.axis = [points[i] for i in order], dims, axis
        self.flat = array.array("d", [v for p in self.points for v in p])

    def node(self, at):
        start, stop, axis = 0, len(self.points), self.axis
        while True:
            middle = start + (stop - start) // 2
            if middle == at:
                return KDNode(self, start, stop, axis)
            start, stop = (start, middle) if at < middle else (middle + 1, stop)
            axis = (axis + 1) % self.dims


def create(point_list=None, dimensions=None, axis=0, sel_axis=None):
    if sel_axis is not None:
        raise mor_ffi.Unsupported("sel_axis")
    if not point_list and not dimensions:
        raise ValueError("either point_list or dimensions must be provided")
    points = list(point_list or ())
    dims = dimensions or len(points[0])
    if any(len(p) != dims for p in points):
        raise ValueError("All Points in the point_list must have the same dimensionality")
    if not 0 <= axis < dims:
        if points:
            raise IndexError("the axis is out of range")
        raise mor_ffi.Unsupported("an axis out of range")
    tree = _Tree(points, dims, axis)
    return KDNode(tree, 0, len(points), axis)
