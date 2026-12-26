"""noise in Blood: Perlin noise in 1 to 3 dimensions and simplex noise in 2 to 4 dimensions."""
import array

import mor_ffi

_lib = mor_ffi.Library("noise")
_p1 = _lib.scalar("noise_perlin1", "f64 i64 f64 f64 i64 i64", "f64")
_p2 = _lib.scalar("noise_perlin2", "f64 f64 i64 f64 f64 f64 f64 i64", "f64")
_p3 = _lib.scalar("noise_perlin3", "f64 f64 f64 i64 f64 f64 i64 i64 i64 i64", "f64")
_s2 = _lib.scalar("noise_simplex2", "f64 f64 i64 f64 f64 f64 f64 f64", "f64")
_s3 = _lib.scalar("noise_simplex3", "f64 f64 f64 i64 f64 f64", "f64")
_s4 = _lib.scalar("noise_simplex4", "f64 f64 f64 f64 i64 f64 f64", "f64")
_grid = _lib.function("noise_simplex2_grid", "[f64] [f64] i64 f64 f64 mut[f64]", None)
_NEVER = 3.4028234663852886e+38
_INT = 2**31


def _result(value):
    if value != value:
        raise mor_ffi.Unsupported("the original's result is not defined for this input")
    return value


def _check(octaves, *whole):
    if octaves <= 0:
        raise ValueError("Expected octaves value > 0")
    for v in (octaves, *whole):
        if not -_INT <= v < _INT:
            raise OverflowError("a whole number is too large")


def pnoise1(x, octaves=1, persistence=0.5, lacunarity=2.0, repeat=1024, base=0):
    _check(octaves, repeat, base)
    return _result(_p1(x, octaves, persistence, lacunarity, repeat, base))


def pnoise2(x, y, octaves=1, persistence=0.5, lacunarity=2.0, repeatx=1024, repeaty=1024, base=0):
    _check(octaves, base)
    return _result(_p2(x, y, octaves, persistence, lacunarity, repeatx, repeaty, base))


def pnoise3(x, y, z, octaves=1, persistence=0.5, lacunarity=2.0, repeatx=1024, repeaty=1024, repeatz=1024, base=0):
    _check(octaves, repeatx, repeaty, repeatz, base)
    return _result(_p3(x, y, z, octaves, persistence, lacunarity, repeatx, repeaty, repeatz, base))


def snoise2(x, y, octaves=1, persistence=0.5, lacunarity=2.0, repeatx=_NEVER, repeaty=_NEVER, base=0.0):
    _check(octaves)
    return _result(_s2(x, y, octaves, persistence, lacunarity, repeatx, repeaty, base))


def snoise3(x, y, z, octaves=1, persistence=0.5, lacunarity=2.0):
    _check(octaves)
    return _result(_s3(x, y, z, octaves, persistence, lacunarity))


def snoise4(x, y, z, w, octaves=1, persistence=0.5, lacunarity=2.0):
    _check(octaves)
    return _result(_s4(x, y, z, w, octaves, persistence, lacunarity))


def snoise2_grid(xs, ys, octaves=1, persistence=0.5, lacunarity=2.0):
    """Not in noise: `snoise2` for each x and y, row by row, in one call. Returns an array.array("d")."""
    _check(octaves)
    xs, ys = array.array("d", xs), array.array("d", ys)
    out = array.array("d", bytes(8 * len(xs) * len(ys)))
    if out:
        _grid(*mor_ffi.view(xs), *mor_ffi.view(ys), octaves, persistence, lacunarity, *mor_ffi.view(out))
        _lib.check()
        for v in out:
            _result(v)
    return out
