import numpy as np
from colormath import color_diff_matrix as original

import mor_ffi

port = mor_ffi.load("colormath")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "graphics",
    "purpose": "How different two colours look",
    "license": "BSD-3-Clause",
    "url": "https://github.com/gtaylor/python-colormath",
    "covers": "`delta_e_cie1976`, `delta_e_cie1994`, `delta_e_cie2000` and `delta_e_cmc` of `color_diff_matrix`",
    "limits": "No conversions between colour spaces. The versions for two colour objects in `color_diff` are not "
              "offered: in the original they fail with NumPy 1.23 or later. Only 64-bit floats, and no weight of 0. "
              "Results are compared with a tolerance of 1e-12. The original already uses NumPy.",
}
NAMES = ["delta_e_cie1976", "delta_e_cie1994", "delta_e_cie2000", "delta_e_cmc"]
WEIGHTS = {"delta_e_cie1994": dict(K_L=2, K_1=0.048, K_2=0.014), "delta_e_cie2000": dict(Kl=2, Kc=1.5, Kh=0.7),
           "delta_e_cmc": dict(pl=1, pc=1)}


def colors(rng, n):
    return rng.uniform([0, -128, -128], [100, 128, 128], (n, 3))


def pair(label, name, a, b, **kw):
    return (f"{name} {label}", lambda: getattr(original, name)(a, b, **kw).tolist(),
            lambda: getattr(port, name)(a, b, **kw).tolist())


def cases():
    rng = np.random.default_rng(1)
    for i in range(30):
        a, b = colors(rng, 1)[0], colors(rng, int(rng.integers(1, 60)))
        if i % 3 == 0:
            b = a + rng.normal(0, 2, b.shape)
        if i % 5 == 0:
            a, b = a.round(), b.round()
        for name in NAMES:
            yield pair(f"#{i}", name, a, b)
            yield pair(f"#{i} weights", name, a, b, **WEIGHTS.get(name, {}))
    grey, z = np.array([50.0, 0, 0]), np.zeros((2, 3))
    dark, line = np.array([15.9, 3, 4]), np.array([[50.0, 0, 9], [50, 0, -9], [50, -9, 0], [50, 9, 0], [50, -9, -0.0]])
    for name in NAMES:
        yield pair("grey and black", name, grey, z)
        yield pair("dark", name, dark, line)
        yield pair("opposite hues", name, line[2], line)
        yield pair("none", name, grey, np.empty((0, 3)))
        yield pair("every second", name, line[1], colors(rng, 20)[::2])
        yield pair("lists", name, [1.0, 2, 3], [[1.0, 2, 3]])
        yield pair("whole numbers", name, np.array([50, 1, 2]), np.array([[50, 3, 4]]))


def benches():
    rng = np.random.default_rng(2)
    a, palette, large = colors(rng, 1)[0], colors(rng, 256), colors(rng, 100_000)
    one = palette[:1]
    yield ("CIE 2000, one colour against 256", lambda: original.delta_e_cie2000(a, palette).tolist(),
           lambda: port.delta_e_cie2000(a, palette).tolist())
    yield ("CIE 2000, one colour against 100,000", lambda: original.delta_e_cie2000(a, large).tolist(),
           lambda: port.delta_e_cie2000(a, large).tolist())
    yield ("CIE 1976, one colour against 256", lambda: original.delta_e_cie1976(a, palette).tolist(),
           lambda: port.delta_e_cie1976(a, palette).tolist())
    yield ("CIE 2000, two colours", lambda: original.delta_e_cie2000(a, one).tolist(),
           lambda: port.delta_e_cie2000(a, one).tolist())
