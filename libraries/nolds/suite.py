import importlib.resources
import warnings

import mor_ffi
import numpy as np

# nolds 0.6.3 asks for the files of a module, which Python knows only from version 3.12 on.
_files = importlib.resources.files
importlib.resources.files = lambda name: _files("nolds" if name == "nolds.datasets" else name)
import nolds  # noqa: E402

importlib.resources.files = _files

port = mor_ffi.load("nolds")
TOLERANCE = 1e-8
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "science",
    "purpose": "Entropy, fractal dimension and memory of time series",
    "license": "MIT",
    "url": "https://github.com/CSchoel/nolds",
    "covers": "`sampen`, `corr_dim`, `hurst_rs` and `dfa`",
    "limits": "Lines are only fitted with `fit='poly'`, so the default `fit='RANSAC'` is refused. No `lyap_r`, `lyap_e` or "
              "`mfhurst_b`, no NaN or infinity, and only straight trends in `dfa`. Results may differ in the last digits "
              "(1e-8). `corr_dim` counts all radii in one pass and `sampen` stops early at the first value that is too "
              "far away, which explains part of the gain.",
}


def _series(rng, k):
    n = int(rng.integers(20, 200))
    x = rng.normal(size=n)
    if k % 3 == 1:
        x = np.cumsum(x)
    if k % 3 == 2:
        x = rng.integers(0, 6, n)
    return x


def cases():
    rng = np.random.default_rng(1)
    pairs = [(nolds, nolds.rowwise_chebyshev, nolds.rowwise_euclidean), (port, port.rowwise_chebyshev, port.rowwise_euclidean)]

    def both(label, f):
        return label, lambda: float(f(*pairs[0])), lambda: float(f(*pairs[1]))

    for k in range(50):
        x = _series(rng, k)
        m, lag = int(rng.integers(1, 5)), int(rng.integers(1, 3))
        yield both(f"sampen {k}", lambda n, c, e: n.sampen(x))
        yield both(f"sampen options {k}", lambda n, c, e: n.sampen(x, m, None, lag, e if k % 2 else c, k % 4 > 1))
        yield both(f"sampen tolerance {k}", lambda n, c, e: n.sampen(x, 2, 1, closed=k % 2 == 0))
        yield both(f"corr_dim {k}", lambda n, c, e: n.corr_dim(x, m, lag, fit="poly"))
        yield both(f"corr_dim wide {k}", lambda n, c, e: n.corr_dim(x, 9, 1, [1.0, 3.0, 2.0, 5.5], c if k % 2 else e, "poly"))
        yield both(f"hurst {k}", lambda n, c, e: n.hurst_rs(x, fit="poly", corrected=k % 2 == 0, unbiased=k % 3 == 0))
        yield both(f"dfa {k}", lambda n, c, e: n.dfa(x, fit_exp="poly", overlap=k % 2 == 0))
    long = rng.normal(size=3000)
    yield both("hurst long", lambda n, c, e: n.hurst_rs(long, fit="poly"))
    yield both("hurst large parts", lambda n, c, e: n.hurst_rs(long, [100, 340, 341, 700], fit="poly"))
    yield both("dfa long", lambda n, c, e: n.dfa(long, fit_exp="poly"))
    same = np.full(60, 3.0)
    for label, f in [("sampen", lambda n, c, e: n.sampen(same)), ("hurst", lambda n, c, e: n.hurst_rs(same, fit="poly")),
                     ("dfa", lambda n, c, e: n.dfa(same, fit_exp="poly")),
                     ("corr_dim", lambda n, c, e: n.corr_dim(same, 2, fit="poly"))]:
        yield both(f"{label} equal values", f)
    x = np.arange(8.0)
    yield both("too short", lambda n, c, e: n.sampen([1.0, 2.0]))
    yield both("too short for lag", lambda n, c, e: n.corr_dim(x, 5, 3, fit="poly"))
    yield both("one nval", lambda n, c, e: n.dfa(x, [4], fit_exp="poly"))
    yield both("small nval", lambda n, c, e: n.dfa(x, [1, 4], fit_exp="poly"))
    yield both("large nval", lambda n, c, e: n.dfa(x, [4, 8], fit_exp="poly"))
    yield both("bad fit", lambda n, c, e: n.dfa(x, fit_exp="other"))
    yield both("default fit", lambda n, c, e: n.hurst_rs(long))


def benches():
    rng = np.random.default_rng(2)
    x = rng.normal(size=1000)
    walk = np.cumsum(rng.normal(size=400))
    small = rng.normal(size=20)
    yield "Sample entropy of 1,000 values", lambda: float(nolds.sampen(x)), lambda: port.sampen(x)
    yield "Correlation dimension of 400 values", lambda: float(nolds.corr_dim(walk, 3, fit="poly")), \
        lambda: port.corr_dim(walk, 3, fit="poly")
    yield "Fluctuation analysis of 1,000 values", lambda: float(nolds.dfa(x, fit_exp="poly")), \
        lambda: port.dfa(x, fit_exp="poly")
    yield "Sample entropy of 20 values", lambda: float(nolds.sampen(small, tolerance=1.0)), \
        lambda: port.sampen(small, tolerance=1.0)
