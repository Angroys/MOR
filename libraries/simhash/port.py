"""simhash in Blood: `Simhash` with `value` and `distance`."""
from array import array
from collections.abc import Iterable
from numbers import Integral

import mor_ffi

_lib = mor_ffi.Library("simhash")
_text = _lib.bytes_out("simhash_text", "[u8] u64")
_features = _lib.bytes_out("simhash_features", "[u8] [u32] [u32] u64")
_distance = _lib.scalar("simhash_distance", "u64 u64")
_MASK = 2**64 - 1


class Simhash:
    def __init__(self, value, f=64, reg=None, hashfunc=None, log=None):
        if f % 8:
            raise ValueError("f must be a multiple of 8")
        if reg is not None or hashfunc is not None:
            raise mor_ffi.Unsupported("another pattern or hash function")
        self.f = f
        if isinstance(value, Simhash):
            self.value = value.value
        elif isinstance(value, str):
            self._check_size()
            # A lone surrogate is not a word character, and neither is the "?" that replaces it.
            self.value = int.from_bytes(_text(value.encode("utf-8", "replace"), f // 8), "big")
        elif isinstance(value, Iterable):
            self.value = self._of_features(value)
        elif isinstance(value, Integral):
            self.value = value
        else:
            raise TypeError(f"Bad parameter with type {type(value)}")

    def _check_size(self):
        if not 0 < self.f <= 128:
            raise ValueError("the hash has 128 bits")

    def _of_features(self, features):
        if isinstance(features, dict):
            features = features.items()
        parts, weights, weight = [], array("I"), 1
        for feature in features:
            if not isinstance(feature, str):
                feature, weight = feature  # as in the original, it also counts for the features after it without a weight
                if not isinstance(weight, int) or not 0 <= weight < 2**32:
                    raise mor_ffi.Unsupported("only whole weights from 0 to 2^32 - 1")
            parts.append(feature.encode("utf-8"))
            weights.append(weight)
        if not parts:
            return 0
        self._check_size()
        lengths = array("I", map(len, parts))
        data = _features(b"".join(parts), *mor_ffi.view(lengths), *mor_ffi.view(weights), self.f // 8)
        return int.from_bytes(data, "big")

    def __eq__(self, other):
        return self.value == other.value

    def distance(self, another):
        if self.f != another.f:
            raise ValueError("the fingerprints have different sizes")
        a, b = self.value & ((1 << self.f) - 1), another.value & ((1 << self.f) - 1)
        total = 0
        while a or b:
            total += _distance(a & _MASK, b & _MASK) - 1
            a >>= 64
            b >>= 64
        return total
