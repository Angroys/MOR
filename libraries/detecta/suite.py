import warnings

import detecta
import numpy as np
import mor_ffi

port = mor_ffi.load("detecta")
warnings.filterwarnings("ignore", category=RuntimeWarning)

LIBRARY = {
    "topic": "science",
    "purpose": "Peaks, onsets, repeated values and abrupt changes in a signal",
    "license": "MIT",
    "url": "https://github.com/demotu/detecta",
    "covers": "`detect_peaks`, `detect_onset`, `detect_seq` and `detect_cusum` with all their detection options",
    "limits": "No plots, so `detect_cusum` needs `show=False`, and no `max_alert` messages. `detect_peaks` refuses two peaks of the "
              "same height that are closer than `mpd`, because the original then depends on an unstable sort of NumPy. The gain "
              "with `mpd` comes partly from looking only at the neighbors of a peak.",
}


def plain(x):
    if isinstance(x, tuple):
        return [plain(v) for v in x]
    return [x.dtype.kind, list(x.shape), x.tolist()]


def signal(rng, n):
    x = np.sin(np.linspace(0, rng.uniform(2, 60), n)) * rng.uniform(0.5, 3) + rng.normal(size=n) * rng.uniform(0.02, 1)
    kind = rng.integers(5)
    if kind == 1:
        x = np.round(x, 1)
    if kind == 2 and n:
        x[rng.integers(0, n, max(1, n // 12))] = np.nan
    if kind == 3:
        x[n // 3:] += 4
    if kind == 4 and n:
        x[rng.integers(0, n, 2)] = rng.choice([np.inf, -np.inf], 2)
    return x


def pick(rng, items):
    return items[int(rng.integers(len(items)))]


def cases():
    rng = np.random.default_rng(1)
    nan, inf = float("nan"), float("inf")
    small = [[], [1], [1, 2], [0, 1, 0], [1, 0, 1], [0, 1, 0, 2, 0, 3, 0, 2, 0, 1, 0], [0, 1, 1, 0, 1, 1, 0], [-2, 1, -2, 2, 1, 1, 3, 0],
             [0, 0, 2, 0, nan, 0, 2, 3, 3, 0, 1, 1, 0], [1, 0, 0, 0, 1, 1, 1, 0, 1, 0, 0, 0], [nan] * 5, [inf, 1, inf, -inf, 2],
             [0, inf, 0, inf, inf, 0], 5, [[1, 2, 1], [0, 3, 0]], ["a", "b"], [True, False, True], [0.0, -0.0, 0.0], [2 ** 60, 1, 2]]
    signals = small + [signal(rng, int(n)) for n in list(rng.integers(3, 60, 60)) + list(rng.integers(100, 900, 25)) + [9000]]
    for k, x in enumerate(signals):
        for _ in range(4):
            a = dict(mph=pick(rng, [None, None, 0, 0.5, -1]), mpd=pick(rng, [1, 1, 3, 20, 2.5]), threshold=pick(rng, [0, 0, 0.3]),
                     edge=pick(rng, ["rising", "Rising", "falling", None, "other"]), kpsh=pick(rng, [False, True]), valley=pick(rng, [False, True]))
            yield f"peaks {k} {a}", lambda: plain(detecta.detect_peaks(x, **a)), lambda: plain(port.detect_peaks(x, **a))
        a["edge"], a["mpd"] = "both", 1
        yield f"peaks {k} {a}", lambda: plain(detecta.detect_peaks(x, **a)), lambda: plain(port.detect_peaks(x, **a))
        for _ in range(3):
            b = dict(threshold=pick(rng, [0, 0.5, 1, -inf]), n_above=pick(rng, [1, 2, 5]), n_below=pick(rng, [0, 0, 1, 3]),
                     threshold2=pick(rng, [None, 1.2, 0, 2]), n_above2=pick(rng, [1, 3]))
            yield f"onset {k} {b}", lambda: plain(detecta.detect_onset(x, **b)), lambda: plain(port.detect_onset(x, **b))
            c = dict(value=pick(rng, [nan, 0, 1, inf, 0.1, 10]), index=pick(rng, [False, True]), min_seq=pick(rng, [1, 1, 2, 4]))
            yield f"seq {k} {c}", lambda: plain(detecta.detect_seq(x, **c)), lambda: plain(port.detect_seq(x, **c))
            d = dict(threshold=pick(rng, [1, 2, 0.3, 4]), drift=pick(rng, [0, 0.02, 0.5]), ending=pick(rng, [False, True, True]),
                     reference=pick(rng, ["previous", "residual", "run_mean", "mean", 0, 1.5]), alpha=pick(rng, [0.05, 0.4, 1]),
                     n_baseline=pick(rng, [None, None, 1, 30]))
            yield (f"cusum {k} {d}", lambda: plain(detecta.detect_cusum(x, show=False, **d)),
                   lambda: plain(port.detect_cusum(x, show=False, **d)))
    for bad in (dict(reference="x"), dict(alpha=0), dict(alpha=2), dict(n_baseline=0)):
        yield (f"cusum {bad}", lambda: plain(detecta.detect_cusum([1, 2, 3], show=False, **bad)),
               lambda: plain(port.detect_cusum([1, 2, 3], show=False, **bad)))


def benches():
    rng = np.random.default_rng(2)
    t = np.linspace(0, 10, 5000)
    x = np.sin(2 * np.pi * 5 * t) + rng.normal(size=t.size) / 5
    short = x[:200].copy()
    yield ("Peaks of 5,000 samples, 20 apart", lambda: plain(detecta.detect_peaks(x, mph=0, mpd=20)),
           lambda: plain(port.detect_peaks(x, mph=0, mpd=20)))
    yield "Peaks of 200 samples", lambda: plain(detecta.detect_peaks(short)), lambda: plain(port.detect_peaks(short))
    yield ("Onsets in 5,000 samples", lambda: plain(detecta.detect_onset(x, 0.5, n_above=10, n_below=2)),
           lambda: plain(port.detect_onset(x, 0.5, n_above=10, n_below=2)))
    yield ("Changes in 5,000 samples", lambda: plain(detecta.detect_cusum(x, 1.5, 0.1, True, False)),
           lambda: plain(port.detect_cusum(x, 1.5, 0.1, True, False)))
