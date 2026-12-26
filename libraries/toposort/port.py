"""toposort in Blood: `toposort` and `toposort_flatten`."""
import array

import mor_ffi

_lib = mor_ffi.Library("toposort")
_levels = _lib.scalar("toposort_levels", "[u32] [u32] mut[i64]")
_view = mor_ffi.view


class CircularDependencyError(ValueError):
    def __init__(self, data):
        super().__init__("Circular dependencies exist among these items: {"
                         + ", ".join(f"{k}:{v}" for k, v in data.items()) + "}")
        self.data = data


def toposort(data):
    if len(data) == 0:
        return
    number = {item: i for i, item in enumerate(data)}
    # Sets, because an item may be listed twice. An iterator is read here once, as in the original.
    data = {item: dep if isinstance(dep, (set, frozenset)) else set(dep) for item, dep in data.items()}
    items, needs = array.array("I"), array.array("I")
    for i, dep in enumerate(data.values()):
        for e in dep:
            if e not in number:
                number[e] = len(number)
        needs.extend([number[e] for e in dep])
        items.extend([i] * len(dep))
    level = array.array("q", bytes(8 * len(number)))
    count = _levels(*_view(items), *_view(needs), *_view(level))
    result = [set() for _ in range(count + 1)]
    for item, at in zip(number, level):
        result[at].add(item)  # -1 is the last one
    left = result.pop()
    yield from result
    if left:
        gone = number.keys() - left
        raise CircularDependencyError({k: {e for e in dep if e != k} - gone for k, dep in data.items() if k in left})


def toposort_flatten(data, sort=True):
    result = []
    for d in toposort(data):
        result.extend((sorted if sort else list)(d))
    return result
