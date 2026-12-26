"""packaging in Blood: `Version`, `parse`, `canonicalize_version` and `canonicalize_name`."""
import mor_ffi

_lib = mor_ffi.Library("packaging")
_version = _lib.function("packaging_version", "[u8] u8 mut[u8]")
_name = _lib.bytes_out("packaging_name", "[u8] bool", lambda n: n + 1)
_buffer = mor_ffi.ctypes.create_string_buffer
_text = mor_ffi.ctypes.string_at


class InvalidVersion(ValueError):
    pass


class InvalidName(ValueError):
    pass


def _call(raw, form):
    """`None` if the version is not valid."""
    cap = len(raw) * 6 + 64
    out = _buffer(cap)
    n = _version(raw, len(raw), form, out, cap)
    if n < 0:
        return None
    if n == 0 or n > cap:
        _lib.check()
        raise RuntimeError("the buffer is too small")
    return _text(out, n)


def _raw(version):
    if len(version) > 4000:
        raise mor_ffi.Unsupported("a version of more than 4,000 characters")
    try:
        return version.strip().encode("ascii")
    except UnicodeEncodeError:
        return b"?"  # only ASCII is valid


class Version:
    """A version as PEP 440 defines it."""
    __slots__ = ("_canonical", "_key", "_parts_cache")

    def __init__(self, version):
        if not isinstance(version, str):
            raise InvalidVersion(f"Invalid version: {version!r}")
        text = _call(_raw(version), 3)
        if text is None:
            raise InvalidVersion(f"Invalid version: {version!r}")
        self._canonical, _, self._key = text.partition(b"\0")
        self._parts_cache = None

    @property
    def _parts(self):
        if self._parts_cache is None:
            self._parts_cache = _call(self._canonical, 2).decode().split(" ")
        return self._parts_cache

    def __str__(self):
        return self._canonical.decode()

    def __repr__(self):
        return f"<Version('{self}')>"

    def __hash__(self):
        return hash(self._key)

    def __lt__(self, other):
        return self._key < other._key if isinstance(other, Version) else NotImplemented

    def __le__(self, other):
        return self._key <= other._key if isinstance(other, Version) else NotImplemented

    def __eq__(self, other):
        return self._key == other._key if isinstance(other, Version) else NotImplemented

    def __ne__(self, other):
        return self._key != other._key if isinstance(other, Version) else NotImplemented

    def __gt__(self, other):
        return self._key > other._key if isinstance(other, Version) else NotImplemented

    def __ge__(self, other):
        return self._key >= other._key if isinstance(other, Version) else NotImplemented

    @property
    def epoch(self):
        return int(self._parts[0])

    @property
    def release(self):
        return tuple(map(int, self._parts[1].split(".")))

    @property
    def pre(self):
        text = self._parts[2]
        letter = text.rstrip("0123456789")
        return (letter, int(text[len(letter):])) if text else None

    @property
    def post(self):
        return int(self._parts[3]) if self._parts[3] else None

    @property
    def dev(self):
        return int(self._parts[4]) if self._parts[4] else None

    @property
    def local(self):
        return self._parts[5] or None

    @property
    def public(self):
        return str(self).split("+", 1)[0]

    @property
    def base_version(self):
        return f"{self._parts[0]}!{self._parts[1]}" if self._parts[0] != "0" else self._parts[1]

    @property
    def is_prerelease(self):
        return bool(self._parts[4] or self._parts[2])

    @property
    def is_postrelease(self):
        return bool(self._parts[3])

    @property
    def is_devrelease(self):
        return bool(self._parts[4])

    @property
    def major(self):
        return self.release[0]

    @property
    def minor(self):
        return self.release[1] if len(self.release) > 1 else 0

    @property
    def micro(self):
        return self.release[2] if len(self.release) > 2 else 0


def parse(version):
    return Version(version)


def canonicalize_version(version, *, strip_trailing_zero=True):
    raw = version._canonical if isinstance(version, Version) else _raw(version)
    text = _call(raw, 1 if strip_trailing_zero else 0)
    return str(version) if text is None else text.decode()


def canonicalize_name(name, *, validate=False):
    try:
        raw = name.encode("ascii")
    except UnicodeEncodeError:
        if validate:
            raise InvalidName(f"name is invalid: {name!r}") from None
        raise mor_ffi.Unsupported("a name with characters outside ASCII") from None
    try:
        return _name(raw, validate).decode()
    except ValueError:
        raise InvalidName(f"name is invalid: {name!r}") from None
