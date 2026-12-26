"""python-ulid in Blood: `encode` and `decode` of `ulid.base32`, and a `ULID` class for values that already exist."""
import functools
import uuid

import mor_ffi

_lib = mor_ffi.Library("python-ulid")
_encode = _lib.bytes_out("ulid_encode", "[u8]", lambda n: 26)
_decode = _lib.bytes_out("ulid_decode", "[u8]", lambda n: 16)


def encode(binary):
    return _encode(bytes(binary)).decode("ascii")


def decode(encoded):
    return _decode(encoded.encode("utf-8", "surrogatepass"))


@functools.total_ordering
class ULID:
    def __init__(self, value=None):
        if value is None:
            raise mor_ffi.Unsupported("the port does not make new ULIDs")
        if isinstance(value, (bytearray, memoryview)):
            value = bytes(value)
        elif not isinstance(value, bytes):
            raise TypeError("Value has to be of type bytes")
        if len(value) != 16:
            raise ValueError("ULID has to be exactly 16 bytes long.")
        self.bytes = value

    @classmethod
    def from_bytes(cls, bytes_):
        if not isinstance(bytes_, bytes):
            raise TypeError("Value has to be of type bytes")
        return cls(bytes_)

    @classmethod
    def from_str(cls, string):
        if not isinstance(string, str):
            raise TypeError("Value has to be of type str")
        return cls(decode(string))

    @classmethod
    def from_uuid(cls, value):
        if not isinstance(value, uuid.UUID):
            raise TypeError("Value has to be of type UUID")
        return cls(value.bytes)

    @property
    def milliseconds(self):
        return int.from_bytes(self.bytes[:6], "big")

    @property
    def timestamp(self):
        return self.milliseconds / 1000

    @property
    def hex(self):
        return self.bytes.hex()

    def to_uuid(self):
        return uuid.UUID(bytes=self.bytes)

    def __str__(self):
        return encode(self.bytes)

    def __repr__(self):
        return f"ULID({self!s})"

    def __int__(self):
        return int.from_bytes(self.bytes, "big")

    def __hash__(self):
        return hash(self.bytes)

    def _key(self, other):
        if isinstance(other, ULID):
            return other.bytes
        raise mor_ffi.Unsupported("the port compares a ULID only with another ULID")

    def __eq__(self, other):
        return self.bytes == self._key(other)

    def __lt__(self, other):
        return self.bytes < self._key(other)
