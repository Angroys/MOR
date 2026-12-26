"""tinysegmenter in Blood: `TinySegmenter().tokenize(text)`."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("tinysegmenter")
_split = _lib.scalar("tinysegmenter_split", "[u32] mut[u32]")


class TinySegmenter:
    def tokenize(self, text):
        if text == "":
            return []
        n = len(text)
        ends = (ctypes.c_uint32 * n)()
        count = _split(text.encode("utf-32-le", "surrogatepass"), n, ends, n) - 1
        words, start = [], 0
        for end in ends[:count]:
            words.append(text[start:end])
            start = end
        words.append(text[start:])
        return words
