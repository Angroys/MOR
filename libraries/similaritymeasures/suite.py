import warnings

import mor_ffi
import numpy as np
import similaritymeasures as original

port = mor_ffi.load("similaritymeasures")
TOLERANCE = 1e-9
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "science",
    "purpose": "Measuring how alike two curves are",
    "license": "MIT",
    "url": "https://github.com/cjekel/similarity_measures",
    "covers": "`frechet_dist`, `dtw`, `dtw_path`, `area_between_two_curves`, `curve_length_measure` and `pcm`",
    "limits": "`dtw` knows the metrics euclidean, cityblock, chebyshev and sqeuclidean. No NaN or infinity. The three "
              "curve functions need float64 arrays. Results may differ in the last digits (1e-9). The original already "
              "uses compiled NumPy and SciPy for some steps.",
}


def _curve(rng, n, dim=2):
    t = np.linspace(0, 5, n) if n else np.zeros(0)
    columns = [t + rng.random(n) * 0.05] + [np.sin(t + rng.random()) + 2 + rng.random(n) * 0.2 for _ in range(dim - 1)]
    return np.stack(columns, axis=1)


def _plain(r):
    return [float(r[0]), r[1].tolist()]


def cases():
    rng = np.random.default_rng(1)
    for k in range(50):
        a, b = _curve(rng, rng.integers(1, 40)), _curve(rng, rng.integers(1, 40))
        if k % 5 == 0:
            a, b = rng.random(a.shape), rng.random(b.shape)
        for name in ("frechet_dist", "area_between_two_curves", "curve_length_measure", "pcm"):
            if name in ("curve_length_measure", "pcm") and min(len(a), len(b)) < 3:
                continue
            f, g = getattr(original, name), getattr(port, name)
            yield f"{name} {k} {len(a)} {len(b)}", lambda: float(f(a, b)), lambda: g(a, b)
        yield f"pcm scaled {k}", lambda: float(original.pcm(a, b, True)), lambda: port.pcm(a, b, True)
        metric = ["euclidean", "cityblock", "chebyshev", "sqeuclidean"][k % 4]
        yield f"dtw {k} {metric}", lambda: _plain(original.dtw(a, b, metric)), lambda: _plain(port.dtw(a, b, metric))
        d = original.dtw(a, b)[1]
        yield f"path {k}", lambda: original.dtw_path(d).tolist(), lambda: port.dtw_path(d).tolist()
        c = _curve(rng, 12, 3)
        e = _curve(rng, 9, 3)
        p = [1, 2, 3, 1.5, np.inf][k % 5]
        yield f"frechet 3-D p={p} {k}", lambda: float(original.frechet_dist(c, e, p)), lambda: port.frechet_dist(c, e, p)
    same = _curve(rng, 20)
    line = np.array([[0.0, 1.0], [0.0, 1.0], [0.0, 1.0]])
    for name in ("frechet_dist", "area_between_two_curves", "curve_length_measure", "pcm"):
        f, g = getattr(original, name), getattr(port, name)
        yield f"{name} equal curves", lambda: float(f(same, same)), lambda: g(same, same)
        yield f"{name} no length", lambda: float(f(line, same)), lambda: g(line, same)
        yield f"{name} no length 2", lambda: float(f(same, line)), lambda: g(same, line)
    a, b = np.zeros((3, 2)), np.zeros((3, 3))
    yield "other columns", lambda: original.frechet_dist(a, b), lambda: port.frechet_dist(a, b)
    for p in (0, 0.5, -1, float("nan")):
        yield f"p {p}", lambda: float(original.frechet_dist(same, line, p)), lambda: port.frechet_dist(same, line, p)
    none = np.zeros((0, 2))
    yield "empty frechet", lambda: original.frechet_dist(none, a), lambda: port.frechet_dist(none, a)
    yield "empty dtw", lambda: original.dtw(none, a), lambda: port.dtw(none, a)
    yield "list area", lambda: original.area_between_two_curves([[0.0, 1.0]], [[0.0, 2.0]]), \
        lambda: port.area_between_two_curves([[0.0, 1.0]], [[0.0, 2.0]])
    yield "metric", lambda: float(original.dtw(same, same, "canberra")[0]), lambda: port.dtw(same, same, "canberra")[0]


def benches():
    rng = np.random.default_rng(2)
    a, b = _curve(rng, 200), _curve(rng, 200)
    c, d = _curve(rng, 200), _curve(rng, 100)
    s, t = _curve(rng, 5), _curve(rng, 5)
    yield "Frechet distance of two curves with 200 points", lambda: float(original.frechet_dist(a, b)), \
        lambda: port.frechet_dist(a, b)
    yield "Area between curves with 200 and 100 points", lambda: float(original.area_between_two_curves(c, d)), \
        lambda: port.area_between_two_curves(c, d)
    yield "Partial curve mapping, 200 points", lambda: float(original.pcm(a, b)), lambda: port.pcm(a, b)
    yield "Frechet distance of two curves with 5 points", lambda: float(original.frechet_dist(s, t)), \
        lambda: port.frechet_dist(s, t)
