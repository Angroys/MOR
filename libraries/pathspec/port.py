"""pathspec in Blood: `GitIgnoreSpec` with `match_file` and `match_files`."""
import os

import mor_ffi

_lib = mor_ffi.Library("pathspec")
_match = _lib.function("pathspec_match", "[u8] [u8] mut[u8]")


class GitIgnorePatternError(ValueError):
    pass


def _encode(texts, what):
    joined = "\0".join(texts)
    if joined.count("\0") != len(texts) - 1:
        raise mor_ffi.Unsupported(f"a zero byte in a {what}")
    try:
        return joined.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None


def normalize_file(file):
    name = os.fspath(file)
    if os.sep != "/":
        name = name.replace(os.sep, "/")
    return name[1:] if name.startswith("/") else name[2:] if name.startswith("./") else name


class GitIgnoreSpec:
    """Decides which paths the lines of a .gitignore file cover, as Git does."""

    def __init__(self, patterns):
        self._patterns = _encode(patterns, "pattern")
        self._run([""])  # refuses invalid patterns now

    @classmethod
    def from_lines(cls, lines, pattern_factory=None):
        if lines == "gitignore":
            lines, pattern_factory = pattern_factory, lines
        if pattern_factory not in (None, "gitignore"):
            raise mor_ffi.Unsupported("other kinds of patterns")
        if isinstance(lines, str):
            raise mor_ffi.Unsupported("one text instead of lines")
        lines = list(lines)
        if not all(isinstance(line, str) for line in lines):
            raise mor_ffi.Unsupported("lines that are not text")
        return cls(lines or [""])

    def _run(self, names):
        data = _encode(names, "path")
        if b"\n" in data:
            raise mor_ffi.Unsupported("a line break in a path")
        out = (mor_ffi.ctypes.c_char * len(names))()
        n = _match(self._patterns, len(self._patterns), data, len(data), out, len(names))
        if n < 0:
            raise GitIgnorePatternError("Invalid git pattern")
        if n == 0:
            _lib.check()
        return out.raw

    def match_file(self, file):
        return self._run([normalize_file(file)]) == b"\1"

    def match_files(self, files, *, negate=False):
        files = list(files)
        if not files:
            return iter(())
        wanted = 0 if negate else 1
        flags = self._run([normalize_file(f) for f in files])
        return iter([f for f, flag in zip(files, flags) if flag == wanted])
