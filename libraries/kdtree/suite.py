import random

import kdtree
import mor_ffi

port = mor_ffi.load("kdtree")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Finding the nearest points in space",
    "license": "ISC",
    "url": "https://github.com/stefankoegl/kdtree",
    "covers": "`create`, `search_knn`, `search_nn`, `search_nn_dist`, `range_search`, `inorder` and the nodes",
    "limits": "The tree is built once: no `add`, `remove` or `rebalance`. No own distance or axis functions, and searches "
              "start at the root. Distances agree to 15 digits: the original squares with `math.pow`, which "
              "rounds the last bit differently in about 1 of 1,000 cases.",
}
TOLERANCE = 1e-15


def shape(node):
    if not node:
        return None
    return node.data, node.axis, shape(node.left), shape(node.right)


def near(found):
    return [(n.data, d) for n, d in found]


def cases():
    rng = random.Random(1)
    for i in range(60):
        dims, n = rng.randrange(1, 5), rng.randrange(1, 80)
        draw = (lambda: rng.uniform(-50, 50)) if i % 2 else (lambda: rng.randrange(6))
        points = [tuple(draw() for _ in range(dims)) for _ in range(n)]
        axis = rng.randrange(dims)
        a, b = kdtree.create(points, axis=axis), port.create(points, axis=axis)
        q = [draw() for _ in range(dims)]
        k, limit = rng.randrange(1, 12), rng.choice([0.5, 4, 400])
        low = [draw() for _ in range(dims)]
        high = [v + abs(draw()) for v in low]
        yield f"tree {i}", lambda: shape(a), lambda: shape(b)
        yield f"in order {i}", lambda: [x.data for x in a.inorder()], lambda: [x.data for x in b.inorder()]
        yield f"height {i}", lambda: a.height(), lambda: b.height()
        yield f"knn {i}", lambda: near(a.search_knn(q, k)), lambda: near(b.search_knn(q, k))
        yield f"nn {i}", lambda: near([a.search_nn(q)]), lambda: near([b.search_nn(q)])
        yield f"within {i}", lambda: a.search_nn_dist(q, limit), lambda: b.search_nn_dist(q, limit)
        yield f"box {i}", lambda: [x.data for x in a.range_search(low, high)], \
            lambda: [x.data for x in b.range_search(low, high)]
    points = [(rng.random(), rng.random()) for _ in range(2000)]
    e, f = kdtree.create(points), port.create(points)
    for i in range(100):
        q = (rng.random(), rng.random())
        yield f"10 of 2,000 {i}", lambda: near(e.search_knn(q, 10)), lambda: near(f.search_knn(q, 10))
    a, b = kdtree.create([(1, 2), (3, 4)]), port.create([(1, 2), (3, 4)])
    c, d = kdtree.create(dimensions=2), port.create(dimensions=2)
    yield "empty", lambda: c.search_knn((1, 2), 3), lambda: d.search_knn((1, 2), 3)
    yield "empty tree", lambda: shape(c), lambda: shape(d)
    for name, args in [("search_knn", ((1, 2), 0)), ("search_nn", ((1,),)), ("search_nn", ((1, 2, 3),)),
                    ("range_search", ((1, 1), (0, 5))), ("range_search", ((1,), (2,))), ("search_nn_dist", ((1, "a"), 2))]:
        yield f"{name}{args}", lambda: str(getattr(a, name)(*args)), lambda: str(getattr(b, name)(*args))
    yield "nothing in an empty tree", lambda: c.search_nn((1, 2)), lambda: d.search_nn((1, 2))
    for args in [(), ([],), ([(1, 2), (1,)],), ([(1, 2)], 3), ([(1, 2)], None, 5), ([[1, 2], [3, 4]],), ([("a",), (1,)],)]:
        yield f"create{args}", lambda: shape(kdtree.create(*args)), lambda: shape(port.create(*args))


def benches():
    rng = random.Random(2)
    points = [(rng.random(), rng.random()) for _ in range(2000)]
    queries = [(rng.random(), rng.random()) for _ in range(100)]
    few = [(rng.random(), rng.random()) for _ in range(5)]
    a, b = kdtree.create(points), port.create(points)
    yield ("Nearest of 2,000 points, 100 times", lambda: near([a.search_nn(q) for q in queries]),
           lambda: near([b.search_nn(q) for q in queries]))
    yield ("10 nearest of 2,000 points, 100 times", lambda: [near(a.search_knn(q, 10)) for q in queries],
           lambda: [near(b.search_knn(q, 10)) for q in queries])
    yield ("Build a tree of 2,000 points", lambda: kdtree.create(points).data, lambda: port.create(points).data)
    yield ("Build a tree of 5 points and search once", lambda: kdtree.create(few).search_nn((0.5, 0.5))[1],
           lambda: port.create(few).search_nn((0.5, 0.5))[1])
