"""munkres in Blood: `Munkres().compute`, `make_cost_matrix` and `DISALLOWED`."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("munkres")
_compute = _lib.scalar("munkres_compute", "u64 u64 [f64] mut[u64]")
_view = mor_ffi.view


class _Disallowed:
    def __repr__(self):
        return "DISALLOWED"


DISALLOWED = _Disallowed()


class UnsolvableMatrix(ValueError):
    def __init__(self, message="Matrix cannot be solved!", rows=(), cols=()):
        super().__init__(message)
        self.rows, self.cols = tuple(rows), tuple(cols)


def _as_lists(matrix):
    for name in ("to_numpy", "tolist"):
        if hasattr(matrix, name):
            matrix = getattr(matrix, name)()
    rows = []
    for row in matrix:
        if isinstance(row, (str, bytes)):
            raise TypeError("cost matrix must be a sequence of rows")
        rows.append(list(row))
    return rows


_PLAIN = {int, float, bool}


def _numbers(row, i):
    """The row with infinity for DISALLOWED, and whether it has floats."""
    kinds = set(map(type, row))
    if _Disallowed in kinds:
        row = [math.inf if v is DISALLOWED else v for v in row]
        kinds.discard(_Disallowed)
    if not kinds <= _PLAIN:
        for j, v in enumerate(row):
            if not hasattr(v, "__float__") or isinstance(v, str):
                raise TypeError(f"cell [{i}][{j}] is not a number: {v!r}")
        raise mor_ffi.Unsupported("only costs of type int and float")
    try:
        return array.array("d", row), int in kinds
    except OverflowError:
        raise mor_ffi.Unsupported("integers that are too large") from None


class Munkres:
    def pad_matrix(self, matrix, pad_value=0):
        rows = _as_lists(matrix)
        size = max(max((len(row) for row in rows), default=0), len(rows))
        rows = [row + [pad_value] * (size - len(row)) for row in rows]
        return rows + [[pad_value] * size for _ in range(size - len(rows))]

    def compute(self, cost_matrix):
        rows = _as_lists(cost_matrix)
        if not rows:
            return []
        n, m = len(rows), len(rows[0])
        flat, whole = array.array("d"), False
        for i, row in enumerate(rows):
            if len(row) != m:
                raise ValueError(f"cost matrix is not rectangular: row {i} has {len(row)} entries but row 0 has {m}")
            numbers, ints = _numbers(row, i)
            whole = whole or ints
            flat.extend(numbers)
        if m == 0:
            return []
        if whole and max((abs(v) for v in flat if v - v == 0), default=0) * (n + m + 4) >= 2 ** 53:
            raise mor_ffi.Unsupported("integers that are too large")
        out = array.array("Q", bytes(8 * (2 * min(n, m) + n + m + 4)))
        count = _compute(n, m, *_view(flat), *_view(out))
        if count == -3:
            a, b = out[0], out[1]
            left, right = out[2:2 + a].tolist(), out[2 + a:2 + a + b].tolist()
            names = ("column", "row") if n > m else ("row", "column")
            if a == 1 and not b:
                message = f"{names[0].capitalize()} {left[0]} is entirely DISALLOWED."
            else:
                message = (f"No complete assignment exists: {names[0]}s {left} can only be matched to {names[1]}s {right} "
                           f"({a} {names[0]}s compete for {b} {names[1]}{'' if b == 1 else 's'}).")
            raise UnsolvableMatrix(message, *((right, left) if n > m else (left, right)))
        if count < 0:
            mor_ffi.refuse("munkres_compute", count)
        flat = out[:2 * count].tolist()
        return list(zip(flat[::2], flat[1::2]))


def make_cost_matrix(profit_matrix, inversion_function=None):
    rows = _as_lists(profit_matrix)

    def forbidden(v):
        return v is DISALLOWED or isinstance(v, (int, float)) and v == math.inf
    if inversion_function is None:
        top = max((v for row in rows for v in row if not forbidden(v)), default=0)

        def inversion_function(v):
            return top - v
    return [[v if forbidden(v) else inversion_function(v) for v in row] for row in rows]
