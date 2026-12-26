"""semver in Blood: `Version.parse`, comparing, sorting and bumping."""
import functools

import mor_ffi

_lib = mor_ffi.Library("semver")
_parse = _lib.scalar("semver_parse", "[u8] bool mut[u64]")
_compare = _lib.scalar("semver_compare", "[u8] [u8]")
_bump = _lib.function("semver_bump", "[u8] u8 [u8] mut[u8]")
_Parts = mor_ffi.ctypes.c_uint64 * 9


def _text(value):
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    if not isinstance(value, str):
        raise TypeError(f"not expecting type '{type(value)}'")
    if len(value) > Version.MAX_LENGTH:
        raise ValueError(f"Version string exceeds maximum length of {Version.MAX_LENGTH} characters")
    return value


@functools.total_ordering
class Version:
    """A semantic version. Make one with `parse`, or from its parts."""
    __slots__ = ("_raw", "_parts")
    MAX_LENGTH = 255

    def __init__(self, major, minor=0, patch=0, prerelease=None, build=None):
        numbers = [int(n) for n in (major, minor, patch)]
        if min(numbers) < 0:
            raise ValueError("Version numbers must be non-negative.")
        text = "%d.%d.%d" % tuple(numbers)
        if prerelease is not None:
            text += f"-{prerelease}"
        if build is not None:
            text += f"+{build}"
        self._set(_text(text), False)

    def _set(self, text, optional):
        raw = text.encode("utf-8", "replace")
        parts = _Parts()
        if _parse(raw, len(raw), optional, parts, 9) < 0:
            raise ValueError(f"{text} is not valid SemVer string")
        if optional and not parts[4]:
            end = parts[2] or parts[0]
            raw = raw[:end] + (b".0" if parts[2] else b".0.0") + raw[end:]
            _parse(raw, len(raw), False, parts, 9)
        self._raw = raw
        self._parts = parts

    @classmethod
    def parse(cls, version, optional_minor_and_patch=False):
        self = cls.__new__(cls)
        self._set(_text(version), optional_minor_and_patch)
        return self

    @classmethod
    def is_valid(cls, version):
        try:
            cls.parse(version)
            return True
        except ValueError:
            return False

    @property
    def major(self):
        return int(self._raw[:self._parts[0]])

    @property
    def minor(self):
        return int(self._raw[self._parts[1]:self._parts[2]])

    @property
    def patch(self):
        return int(self._raw[self._parts[3]:self._parts[4]])

    @property
    def prerelease(self):
        return self._raw[self._parts[5]:self._parts[6]].decode() or None

    @property
    def build(self):
        return self._raw[self._parts[7]:self._parts[8]].decode() or None

    def to_tuple(self):
        return self.major, self.minor, self.patch, self.prerelease, self.build

    def to_dict(self):
        return dict(zip(("major", "minor", "patch", "prerelease", "build"), self.to_tuple()))

    def __iter__(self):
        yield from self.to_tuple()

    def __str__(self):
        return self._raw.decode()

    def __repr__(self):
        return "Version(%s)" % ", ".join("%s=%r" % item for item in self.to_dict().items())

    def __hash__(self):
        return hash(self._raw.split(b"+")[0])

    def compare(self, other):
        if isinstance(other, (str, bytes)):
            other = Version.parse(other)
        elif isinstance(other, dict):
            other = Version(**other)
        elif isinstance(other, (tuple, list)):
            other = Version(*other)
        elif not isinstance(other, Version):
            raise TypeError(f"Expected str, bytes, dict, tuple, list, or Version instance, but got {type(other)}")
        a, b = self._raw, other._raw
        return _compare(a, len(a), b, len(b)) - 2

    def __eq__(self, other):
        return self.compare(other) == 0 if isinstance(other, Version) else NotImplemented

    def __lt__(self, other):
        a, b = self._raw, other._raw
        return _compare(a, len(a), b, len(b)) == 1

    def _next(self, part, token=""):
        try:
            token = str(token).encode("ascii")
        except UnicodeEncodeError:
            raise ValueError(f"{token!r} is not a valid token") from None
        cap = 600 + len(token)
        out = (mor_ffi.ctypes.c_char * cap)()
        n = _bump(self._raw, len(self._raw), part, token, len(token), out, cap)
        if n < 0:
            mor_ffi.refuse("semver_bump", n)
        if n == 0:
            _lib.check()
        return type(self).parse(mor_ffi.ctypes.string_at(out, n))

    def bump_major(self):
        return self._next(0)

    def bump_minor(self):
        return self._next(1)

    def bump_patch(self):
        return self._next(2)

    def bump_prerelease(self, token="rc", bump_when_empty=False):
        return self._next(4 if bump_when_empty else 3, "rc" if token is None else token)

    def bump_build(self, token="build"):
        return self._next(5, "build" if token is None else token)

    def finalize_version(self):
        return self._next(6)

    def match(self, match_expr):
        prefix = match_expr[:2]
        if prefix in (">=", "<=", "==", "!="):
            version = match_expr[2:]
        elif prefix and prefix[0] in "<>":
            prefix, version = prefix[0], match_expr[1:]
        elif match_expr and match_expr[0] in "0123456789":
            prefix, version = "==", match_expr
        else:
            raise ValueError(f"match_expr parameter should be in format <op><ver>. You provided: {match_expr!r}")
        c = self.compare(version)
        return {">": c > 0, "<": c < 0, ">=": c >= 0, "<=": c <= 0, "==": c == 0, "!=": c != 0}[prefix]
