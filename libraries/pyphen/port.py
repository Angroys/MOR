"""pyphen in Blood: `Pyphen` with the American English patterns, or with a `hyph_*.dic` file of your own."""
import array
import ctypes
import pathlib
import re

import mor_ffi

_lib = mor_ffi.Library("pyphen")
_compile = _lib.scalar("pyphen_compile", "[u8] mut[u32]")
_positions = _lib.scalar("pyphen_positions", "[u32] [u8] i64 i64 mut[u32]")
_insert = _lib.function("pyphen_insert", "[u8] [u8] [u32] i64 i64 [u8] mut[u8]")
_ENGLISH = pathlib.Path(__file__).with_name("hyph_en_US.dic")
_IGNORED = ("%", "#", "LEFTHYPHENMIN", "RIGHTHYPHENMIN", "COMPOUNDLEFTHYPHENMIN", "COMPOUNDRIGHTHYPHENMIN")
_cache = {}


def _load(path):
    data = path.read_bytes()
    encoding = data.split(b"\n", 1)[0].decode().strip()
    if encoding.lower() == "microsoft-cp1251":
        encoding = "cp1251"
    lines = [line.strip() for line in path.read_text(encoding).split("\n")[1:]]
    lines = [line for line in lines if line and not line.startswith(_IGNORED)]
    lines = [re.sub(r"\^{2}([0-9a-f]{2})", lambda m: chr(int(m[1], 16)), line) for line in lines]
    if any("/" in line and "=" in line for line in lines):
        raise mor_ffi.Unsupported("dictionaries that change the spelling at a hyphen are not covered")
    text = "\n".join(lines).encode()
    size = _compile(text, len(text), None, 0)
    tree = array.array("I", bytes(4 * size))
    _compile(text, len(text), *mor_ffi.view(tree))
    return tree


class Pyphen:
    def __init__(self, filename=None, lang=None, left=2, right=2, cache=True):
        if filename is None and (lang or "").replace("-", "_").lower() != "en_us":
            raise mor_ffi.Unsupported("only en_US is included. Pass the file of another dictionary as `filename`")
        path = pathlib.Path(filename) if filename else _ENGLISH
        if not cache or path not in _cache:
            _cache[path] = _load(path)
        self.left, self.right = left, right
        self._tree = _cache[path]
        self._view = mor_ffi.view(self._tree)

    def positions(self, word):
        lower = word.lower().encode()
        out = (ctypes.c_uint32 * (len(lower) + 2))()
        n = _positions(*self._view, lower, len(lower), self.left, len(word) - self.right, out, len(out))
        return out[:n]

    def iterate(self, word):
        for position in reversed(self.positions(word)):
            yield word[:position], word[position:]

    def wrap(self, word, width, hyphen="-"):
        width -= len(hyphen)
        for first, rest in self.iterate(word):
            if len(first) <= width:
                return first + hyphen, rest

    def inserted(self, word, hyphen="-"):
        data, lower, sign = word.encode(), word.lower().encode(), hyphen.encode()
        size = len(data) + (len(data) + 2) * len(sign) + 1
        out = ctypes.create_string_buffer(size)
        n = _insert(data, len(data), lower, len(lower), *self._view, self.left, len(word) - self.right, sign, len(sign), out, size)
        if n == 0:
            _lib.check()
        return out.raw[:n].decode()

    __call__ = iterate
