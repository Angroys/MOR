"""ahocorapy in Blood: `KeywordTree` for text."""
import array

import mor_ffi

_lib = mor_ffi.Library("ahocorapy")
_build = _lib.scalar("ahocorapy_build", "[u32] [u64] mut[u32]")
_search = _lib.scalar("ahocorapy_search", "[u32] [u32] bool mut[u64]")
_view = mor_ffi.view


def _wide(text):
    data = text.encode("utf-32-le", "surrogatepass")
    return data, len(text)


class KeywordTree:
    def __init__(self, case_insensitive=False):
        self._case_insensitive = case_insensitive
        self._keywords = []
        self._automaton = None

    def add(self, keyword):
        if self._automaton is not None:
            raise ValueError("KeywordTree has been finalized. No more keyword additions allowed")
        if not isinstance(keyword, str):
            raise mor_ffi.Unsupported("only text")
        self._keywords.append(keyword)

    def finalize(self):
        if self._automaton is not None:
            raise ValueError("KeywordTree has already been finalized.")
        words = [k.lower() for k in self._keywords] if self._case_insensitive else self._keywords
        ends, n = array.array("Q"), 0
        for w in words:
            n += len(w)
            ends.append(n)
        text = "".join(words)
        width = len(set(text))
        size = (n + 1) * (width + 2) + width + 130
        if size > 100_000_000:
            raise mor_ffi.Unsupported("keywords with too many characters")
        out = array.array("I", bytes(4 * size))
        size = _build(*_wide(text), *_view(ends), *_view(out))
        if size < 0:
            mor_ffi.refuse("ahocorapy_build", size)
        self._automaton = out[:size]
        self._lengths = [len(k) for k in self._keywords]

    def _find(self, text, one):
        if self._automaton is None:
            raise ValueError("KeywordTree has not been finalized. No search allowed. Call finalize() first.")
        if not isinstance(text, str):
            raise mor_ffi.Unsupported("only text")
        if self._case_insensitive:
            text = text.lower()
        data, n = _wide(text)
        out = array.array("Q", bytes(8 * (2 if one else 256)))
        size = _search(*_view(self._automaton), data, n, one, *_view(out))
        if size > len(out):
            out = array.array("Q", bytes(8 * size))
            _search(*_view(self._automaton), data, n, one, *_view(out))
        found, words, lengths = out[:size].tolist(), self._keywords, self._lengths
        return [(words[k], end - lengths[k]) for k, end in zip(found[::2], found[1::2])]

    def search_all(self, text):
        return iter(self._find(text, False))

    def search_one(self, text):
        return next(iter(self._find(text, True)), None)

    search = search_one

    def __str__(self):
        return "ahocorapy KeywordTree"
