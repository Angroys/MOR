"""hyphenate in Blood: `hyphenate_word(word)`, and `Hyphenator` for your own patterns."""
import array
import ctypes
import pathlib

import mor_ffi

_lib = mor_ffi.Library("hyphenate")
_compile = _lib.scalar("hyphenate_compile", "[u8] [u8] mut[u32]")
_split = _lib.scalar("hyphenate_split", "[u32] [u8] u64 mut[u32]")


class Hyphenator:
    def __init__(self, patterns, exceptions=""):
        a, b = patterns.encode(), exceptions.encode()
        tree = array.array("I", bytes(4 * (6 * (len(a) + len(b)) + 16)))
        n = _compile(a, len(a), b, len(b), *mor_ffi.view(tree))
        if n < 0:
            mor_ffi.refuse("hyphenate_compile", n)
        self._tree = tree[:n]
        self._view = mor_ffi.view(self._tree)

    def hyphenate_word(self, word):
        size = len(word)
        if size <= 4:
            return [word]
        lower = word.lower().encode("utf-8", "surrogatepass")
        out = (ctypes.c_uint32 * size)()
        n = _split(*self._view, lower, len(lower), size, out, size) - 1
        pieces, start = [], 0
        for end in out[:n]:
            pieces.append(word[start:end])
            start = end
        pieces.append(word[start:])
        return pieces


hyphenator = Hyphenator(*pathlib.Path(__file__).with_name("patterns.txt").read_text().split("="))
hyphenate_word = hyphenator.hyphenate_word
