"""base58 in Blood: `b58encode` and `b58decode` with the Bitcoin alphabet."""
import mor_ffi

_lib = mor_ffi.Library("base58")
_encode = _lib.bytes_out("base58_encode", "[u8]")
_decode = _lib.bytes_out("base58_decode", "[u8]")


def _bytes(v):
    return v.encode("ascii") if isinstance(v, str) else bytes(v)


def b58encode(v):
    return _encode(_bytes(v))


def b58decode(v):
    return _decode(_bytes(v).rstrip())
