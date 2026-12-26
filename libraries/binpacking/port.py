"""binpacking in Blood: `to_constant_bin_number` and `to_constant_volume`."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("binpacking")
_bin_number = _lib.scalar("binpacking_bin_number", "[f64] u64 f64 f64 mut[u64]")
_volume = _lib.scalar("binpacking_volume", "[f64] f64 f64 f64 mut[u64]")
_view = mor_ffi.view


def _pack(d, weight_pos, key, lower_bound, upper_bound, solve, first):
    """`solve` fills pairs of item and bin. `first` is the number of bins to start with."""
    isdict = isinstance(d, dict)
    if not hasattr(d, "__len__"):
        raise TypeError("d must be iterable")
    if len(d) == 0:
        return [{} if isdict else [] for _ in range(first)]
    if not isdict and hasattr(d[0], "__len__"):
        if weight_pos is not None:
            def key(x):
                return x[weight_pos]
        if key is None:
            raise ValueError("Must provide weight_pos or key for tuple list")
    if isdict:
        names, values = list(d), list(d.values())
    elif key:
        values = [key(v) for v in d]
    else:
        values = d
    if lower_bound is not None and upper_bound is not None and lower_bound >= upper_bound:
        raise Exception("lower_bound is greater or equal to upper_bound")
    if not all(isinstance(v, (int, float)) for v in values):
        if any(isinstance(v, (str, bytes, list, tuple, dict, type(None))) for v in values):
            raise TypeError("the weights must be numbers")
        raise mor_ffi.Unsupported("only weights of type int and float")
    weights = array.array("d", values)
    if not all(map(math.isfinite, weights)) or max(map(abs, weights)) >= 2 ** 53:
        raise mor_ffi.Unsupported("only finite weights below 2**53")
    out = array.array("Q", bytes(16 * len(weights)))
    low = -math.inf if lower_bound is None else lower_bound
    high = math.inf if upper_bound is None else upper_bound
    n = solve(weights, low, high, out)
    if n < 0:
        raise ValueError("there are items but no bins")
    pairs = out[:2 * n].tolist()
    items, where = pairs[::2], pairs[1::2]
    bins = [{} if isdict else [] for _ in range(max([first - 1] + where) + 1)]
    if isdict:
        for i, b in zip(items, where):
            bins[b][names[i]] = values[i]
    else:
        for i, b in zip(items, where):
            bins[b].append(d[i])
    return bins


def to_constant_bin_number(d, N_bin, weight_pos=None, key=None, lower_bound=None, upper_bound=None):
    count = len(range(N_bin))

    def solve(weights, low, high, out):
        return _bin_number(*_view(weights), count, low, high, *_view(out))
    return _pack(d, weight_pos, key, lower_bound, upper_bound, solve, count)


def to_constant_volume(d, V_max, weight_pos=None, key=None, lower_bound=None, upper_bound=None):
    if V_max != V_max or isinstance(V_max, int) and abs(V_max) >= 2 ** 53:
        raise mor_ffi.Unsupported("only a V_max below 2**53")

    def solve(weights, low, high, out):
        return _volume(*_view(weights), V_max, low, high, *_view(out))
    return _pack(d, weight_pos, key, lower_bound, upper_bound, solve, 1)
