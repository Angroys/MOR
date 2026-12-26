import warnings

import mor_ffi
import numpy as np
import pymannkendall as mk

port = mor_ffi.load("pymannkendall")
TOLERANCE = 1e-11
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "science",
    "purpose": "Testing whether a time series goes up or down",
    "license": "MIT",
    "url": "https://github.com/mmhs013/pyMannKendall",
    "covers": "`original_test`, `hamed_rao_modification_test` and `sens_slope`",
    "limits": "The other tests for seasons, regions and several series are missing. One series at a time and no infinity. "
              "Results may differ in the last digits (1e-11). The original already uses NumPy inside its loops.",
}


def _plain(r):
    return [v if isinstance(v, str) else bool(v) if isinstance(v, np.bool_) else float(v) for v in r]


def _series(rng, k):
    n = int(rng.integers(2, 90))
    x = np.cumsum(rng.normal(size=n)) * 0.3 + rng.normal(size=n) + np.arange(n) * rng.normal() * 0.05
    if k % 3 == 0:
        x = np.round(x)
    if k % 5 == 0:
        x[rng.integers(0, n, n // 6)] = np.nan
    return x


def cases():
    rng = np.random.default_rng(1)
    for k in range(80):
        x = _series(rng, k)
        alpha = [0.05, 0.05, 0.01, 0.2][k % 4]
        lag = [None, 1, 3, 200][k % 4]
        yield f"test {k}", lambda: _plain(mk.original_test(x, alpha)), lambda: list(port.original_test(x, alpha))
        yield f"slope {k}", lambda: _plain(mk.sens_slope(x)), lambda: list(port.sens_slope(x))
        yield f"modified {k} lag {lag}", lambda: _plain(mk.hamed_rao_modification_test(x, alpha, lag)), \
            lambda: list(port.hamed_rao_modification_test(x, alpha, lag))
    nan = float("nan")
    for label, x in [("empty", []), ("one", [1.0]), ("two", [1.0, 2.0]), ("three", [3, 1, 2]), ("equal", [4.0] * 9),
                     ("NaN only", [nan, nan]), ("NaN first", [nan, 1.0, 3.0, 2.0, 5.0]), ("ints", list(range(30))),
                     ("one column", [[1.0], [2.0], [4.0], [3.0]]), ("text", ["a", "b"]), ("two columns", [[1, 2], [3, 5]])]:
        for name in ("original_test", "hamed_rao_modification_test", "sens_slope"):
            f, g = getattr(mk, name), getattr(port, name)
            yield f"{name} {label}", lambda: _plain(f(np.array(x))), lambda: list(g(np.array(x)))
    for alpha in (0, 1, 2, 3, -1, 1e-12):
        x = np.arange(12.0)
        yield f"alpha {alpha}", lambda: _plain(mk.original_test(x, alpha)), lambda: list(port.original_test(x, alpha))


def benches():
    rng = np.random.default_rng(2)
    x = np.cumsum(rng.normal(size=365))
    long = np.cumsum(rng.normal(size=2000))
    small = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
    yield "Trend test for 365 values", lambda: _plain(mk.original_test(x)), lambda: list(port.original_test(x))
    yield "Modified test for 365 values", lambda: _plain(mk.hamed_rao_modification_test(x)), \
        lambda: list(port.hamed_rao_modification_test(x))
    yield "Slope of 2,000 values", lambda: _plain(mk.sens_slope(long)), lambda: list(port.sens_slope(long))
    yield "Trend test for 8 values", lambda: _plain(mk.original_test(small)), lambda: list(port.original_test(small))
