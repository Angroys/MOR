"""pathfinding in Blood: `Grid`, `AStarFinder` and `DijkstraFinder`."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("pathfinding")
_find = _lib.scalar("pathfinding_find", "[f64] [bool] u64 bool bool u64 u64 f64 u64 u64 f64 mut[u32]")
_view = mor_ffi.view


class DiagonalMovement:
    always = 1
    never = 2
    if_at_most_one_obstacle = 3
    only_when_no_obstacle = 4


class ExecutionRunsException(Exception):
    pass


def null(dx, dy):
    return 0


def manhattan(dx, dy):
    return dx + dy


def euclidean(dx, dy):
    return math.sqrt(dx * dx + dy * dy)


def chebyshev(dx, dy):
    return max(dx, dy)


def octile(dx, dy):
    f = math.sqrt(2) - 1
    return f * dx + dy if dx < dy else f * dy + dx


# Blood has its own copy of these. The functions here only name them.
_HEURISTICS = {null: 0, manhattan: 1, euclidean: 2, chebyshev: 3, octile: 4}


class GridNode:
    __slots__ = ("x", "y", "_grid")

    def __init__(self, x, y, grid):
        self.x, self.y, self._grid = x, y, grid

    walkable = property(lambda self: bool(self._grid._open[self.y * self._grid.width + self.x]))
    weight = property(lambda self: self._grid._weights[self.y * self._grid.width + self.x])

    def __iter__(self):
        yield self.x
        yield self.y

    def __eq__(self, other):
        return isinstance(other, GridNode) and (self.x, self.y) == (other.x, other.y) and self._grid is other._grid

    def __hash__(self):
        return hash((self.x, self.y))

    def __repr__(self):
        return f"<GridNode({self.x}:{self.y})>"


class Grid:
    def __init__(self, width=0, height=0, matrix=None, grid_id=None, inverse=False):
        if grid_id is not None:
            raise mor_ffi.Unsupported("grid_id")
        if hasattr(matrix, "tolist"):
            matrix = matrix.tolist() or None
        if isinstance(matrix, (list, tuple)):
            height, width = len(matrix), len(matrix[0]) if len(matrix) else 0
            weights = array.array("d")
            for row in matrix:
                if len(row) < width:
                    raise IndexError("the rows have different lengths")
                weights.extend([float(v) for v in row[:width]])
        else:
            weights = array.array("d", [1.0]) * (max(width, 0) * max(height, 0))
        self.width, self.height = width, height
        self._weights = weights
        self._open = array.array("B", [w <= 0 for w in weights] if inverse else [w > 0 for w in weights])
        self.min_weight = min((w for w, o in zip(weights, self._open) if o), default=math.inf)
        self.passable_left_right_border = self.passable_up_down_border = False

    def set_passable_left_right_border(self):
        self.passable_left_right_border = True

    def set_passable_up_down_border(self):
        self.passable_up_down_border = True

    def node(self, x, y):
        # Negative numbers count from the end, as in the original.
        return GridNode(range(self.width)[x], range(self.height)[y], self)

    def inside(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def walkable(self, x, y):
        return self.inside(x, y) and bool(self._open[y * self.width + x])

    def update_node(self, x, y, *, weight=None, walkable=None):
        node = self.node(x, y)
        weight = node.weight if weight is None else weight
        walkable = node.walkable if walkable is None else walkable
        if walkable:
            if weight <= 0:
                raise ValueError("Weight of a walkable node must be positive")
            self.min_weight = min(weight, self.min_weight)
        at = node.y * self.width + node.x
        self._weights[at], self._open[at] = weight, bool(walkable)

    def cleanup(self):
        """The port keeps nothing in the grid between two searches."""


class AStarFinder:
    def __init__(self, heuristic=None, weight=1, diagonal_movement=DiagonalMovement.never, time_limit=math.inf,
                 max_runs=math.inf):
        if time_limit != math.inf:
            raise mor_ffi.Unsupported("time_limit")
        if diagonal_movement not in (1, 2, 3, 4):
            raise mor_ffi.Unsupported("an unknown kind of diagonal movement")
        if not heuristic:
            heuristic = manhattan if diagonal_movement == DiagonalMovement.never else octile
        if heuristic not in _HEURISTICS:
            raise mor_ffi.Unsupported("an own heuristic function")
        self.heuristic, self.weight = heuristic, weight
        self.diagonal_movement, self.max_runs, self.runs = diagonal_movement, max_runs, 0

    def find_path(self, start, end, graph):
        if not isinstance(graph, Grid) or start._grid is not graph or end._grid is not graph:
            raise mor_ffi.Unsupported("only two nodes of one Grid")
        w = graph.width
        out = array.array("I", bytes(4 * (len(graph._weights) + 1)))
        n = _find(*_view(graph._weights), *_view(graph._open), w, graph.passable_left_right_border,
                  graph.passable_up_down_border, _HEURISTICS[self.heuristic], self.diagonal_movement, graph.min_weight,
                  start.y * w + start.x, end.y * w + end.x, self.max_runs, *_view(out))
        self.runs = out[0]
        if n < 0:
            raise ExecutionRunsException(f"{type(self).__name__} run into barrier of {self.max_runs} iterations "
                                         "without finding the destination")
        return [GridNode(at % w, at // w, graph) for at in out[1:n]], self.runs


class DijkstraFinder(AStarFinder):
    def __init__(self, weight=1, diagonal_movement=DiagonalMovement.never, time_limit=math.inf, max_runs=math.inf):
        super().__init__(null, weight, diagonal_movement, time_limit, max_runs)
