import random

import mor_ffi
from pathfinding.core import heuristic
from pathfinding.core.grid import Grid
from pathfinding.finder.a_star import AStarFinder
from pathfinding.finder.dijkstra import DijkstraFinder

port = mor_ffi.load("pathfinding")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Shortest paths on a grid, for example in games",
    "license": "MIT",
    "url": "https://github.com/brean/python-pathfinding",
    "covers": "`Grid`, `AStarFinder` and `DijkstraFinder`, with weights, all kinds of diagonal steps, the built-in "
              "heuristics and borders that can be crossed",
    "limits": "No other finders, graphs, worlds, connected nodes, `grid_str`, `time_limit` or own heuristics. "
              "The nodes do not show the costs of the last search.",
}


def search(ours, matrix, start, end, finder="AStarFinder", h=None, wrap=(False, False), inverse=False, again=False, **options):
    if h:
        options["heuristic"] = getattr(port if ours else heuristic, h)
    grid = (port.Grid if ours else Grid)(matrix=matrix, inverse=inverse)
    if wrap[0]:
        grid.set_passable_left_right_border()
    if wrap[1]:
        grid.set_passable_up_down_border()
    cls = getattr(port, finder) if ours else {"AStarFinder": AStarFinder, "DijkstraFinder": DijkstraFinder}[finder]
    f = cls(**options)
    for _ in range(1 + again):
        path, runs = f.find_path(grid.node(*start), grid.node(*end), grid)
    return [(n.x, n.y) for n in path], runs


def random_grid(rng, w, h, walls, weights=(1,)):
    return [[0 if rng.random() < walls else rng.choice(weights) for _ in range(w)] for _ in range(h)]


def cases():
    rng = random.Random(1)
    for i in range(300):
        w, h = rng.randrange(1, 25), rng.randrange(1, 25)
        weights = rng.choice([(1,), (1, 2, 5), (0.5, 1.5, 3.25), (3, 4)])
        m = random_grid(rng, w, h, rng.choice([0, 0.2, 0.4]), weights)
        a, b = [(rng.randrange(w), rng.randrange(h)) for _ in range(2)]
        o = {"diagonal_movement": 1 + i % 4, "wrap": (rng.random() < 0.3, rng.random() < 0.3), "again": i % 5 == 0}
        if i % 3 == 0:
            o["finder"] = "DijkstraFinder"
        elif i % 3 == 1:
            o["h"] = rng.choice(["null", "manhattan", "euclidean", "chebyshev", "octile"])
        yield f"grid {i}", lambda: search(False, m, a, b, **o), lambda: search(True, m, a, b, **o)
    m = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
    for o in [{"max_runs": 3}, {"max_runs": 0}, {"max_runs": 100}, {"inverse": True}, {"time_limit": 5}]:
        yield f"options {o}", lambda: search(False, m, (0, 0), (2, 2), **o), lambda: search(True, m, (0, 0), (2, 2), **o)
    for grid, a, b in [(m, (0, 0), (0, 0)), (m, (0, 0), (1, 1)), (m, (1, 1), (2, 2)), (m, (3, 0), (0, 0)), (m, (-1, -1), (0, 0)),
                       ([[1, 1], [1]], (0, 0), (1, 0)), ([], (0, 0), (0, 0)), ([[]], (0, 0), (0, 0)), ([["1", "2"]], (0, 0), (1, 0)),
                       ([["a"]], (0, 0), (0, 0)), ([[-1, 1]], (1, 0), (0, 0)), (((1, 1), (1, 1)), (0, 0), (1, 1))]:
        yield f"{grid} {a} {b}", lambda: search(False, grid, a, b), lambda: search(True, grid, a, b)

    def updated(ours, *changes):
        g = (port.Grid if ours else Grid)(matrix=[[1, 1, 1], [2, 2, 2]])
        for x, y, change in changes:
            g.update_node(x, y, **change)
        f = (port.AStarFinder if ours else AStarFinder)()
        path, runs = f.find_path(g.node(0, 0), g.node(2, 0), g)
        return [(n.x, n.y) for n in path], runs, g.min_weight, g.walkable(1, 0), g.node(1, 0).weight
    for changes in [[], [(1, 0, {"walkable": False})], [(1, 0, {"weight": 9})], [(1, 1, {"weight": 0.5})],
                    [(1, 0, {"weight": -1})], [(1, 0, {"weight": -1, "walkable": False})]]:
        yield f"update {changes}", lambda: updated(False, *changes), lambda: updated(True, *changes)


def benches():
    rng = random.Random(2)
    m = random_grid(rng, 100, 100, 0.2, (1, 1, 1, 3))
    small = random_grid(rng, 8, 8, 0.1)
    for g, n in ((m, 99), (small, 7)):
        g[0][0] = g[n][n] = 1

    def ready(grid, finder, matrix, n):
        g = grid(matrix=matrix)

        def go():
            path, runs = finder.find_path(g.node(0, 0), g.node(n, n), g)
            return [(p.x, p.y) for p in path], runs
        return go
    yield ("A* across a grid of 100 x 100, diagonal", ready(Grid, AStarFinder(diagonal_movement=1), m, 99),
           ready(port.Grid, port.AStarFinder(diagonal_movement=1), m, 99))
    yield ("Dijkstra across a grid of 100 x 100", ready(Grid, DijkstraFinder(), m, 99),
           ready(port.Grid, port.DijkstraFinder(), m, 99))
    yield ("A* across a grid of 8 x 8", ready(Grid, AStarFinder(), small, 7), ready(port.Grid, port.AStarFinder(), small, 7))
    yield "Make a grid of 100 x 100", lambda: Grid(matrix=m).width, lambda: port.Grid(matrix=m).width
