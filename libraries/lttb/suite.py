import lttb
import mor_ffi
import numpy as np

port = mor_ffi.load("lttb")

LIBRARY = {
    "topic": "science",
    "purpose": "Thinning out time series for charts without losing the peaks",
    "license": "MIT",
    "url": "https://git.sr.ht/~javiljoen/lttb-numpy",
    "covers": "`downsample` with the default checks",
    "limits": "No own validators. The original already uses NumPy inside each bucket, so the gain is smaller with few, "
              "large buckets.",
}


def _data(rng, n):
    return np.stack([np.cumsum(rng.random(n) + 0.001), np.cumsum(rng.normal(size=n))], axis=1)


def cases():
    rng = np.random.default_rng(1)
    for k in range(140):
        n = int(rng.integers(3, 400))
        data = _data(rng, n)
        if k % 4 == 0:
            data = np.stack([np.arange(n), rng.integers(0, 5, n)], axis=1)
        out = int(rng.integers(0, n + 2))
        yield f"{n} to {out}", lambda: lttb.downsample(data, out).tolist(), lambda: port.downsample(data, out).tolist()
    data = _data(rng, 30)
    wide = np.zeros((9, 3))
    flat = np.zeros((9, 2))
    nan = data.copy()
    nan[4, 1] = np.nan
    inf = data.copy()
    inf[4, 1] = np.inf
    strided = np.asfortranarray(data)[::2]
    for label, bad in [("3 columns", wide), ("same times", flat), ("NaN", nan), ("infinity", inf), ("1-D", wide[0]),
                       ("list", [[0, 1]] * 9), ("strided", strided), ("empty", flat[:0])]:
        yield label, lambda: lttb.downsample(bad, 5).tolist(), lambda: port.downsample(bad, 5).tolist()
        yield label + " all", lambda: lttb.downsample(bad, len(bad)).tolist(), \
            lambda: port.downsample(bad, len(bad)).tolist()


def benches():
    rng = np.random.default_rng(2)
    data = _data(rng, 100_000)
    small = _data(rng, 50)
    yield "Thin 100,000 points to 1,000", lambda: lttb.downsample(data, 1000).tolist(), \
        lambda: port.downsample(data, 1000).tolist()
    yield "Thin 100,000 points to 10", lambda: lttb.downsample(data, 10).tolist(), \
        lambda: port.downsample(data, 10).tolist()
    yield "Thin 50 points to 10", lambda: lttb.downsample(small, 10).tolist(), \
        lambda: port.downsample(small, 10).tolist()
