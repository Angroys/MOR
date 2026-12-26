"""base45 in Blood: `b45encode` and `b45decode`."""
import mor_ffi

_lib = mor_ffi.Library("base45")
_encode = _lib.bytes_out("base45_encode", "[u8]")
_decode = _lib.bytes_out("base45_decode", "[u8]")


def b45encode(buf):
    if not isinstance(buf, (bytes, bytearray, memoryview)):
        if isinstance(buf, str):
            raise TypeError("a bytes-like object is required, not 'str'")
        raise mor_ffi.Unsupported("only bytes, bytearray and memoryview")
    return _encode(bytes(buf))


def b45decode(s):
    if isinstance(s, str):
        s = s.encode()
    elif not isinstance(s, bytes):
        raise TypeError("Type must be 'str' or 'bytes'")
    try:
        return _decode(s)
    except ValueError:
        raise ValueError("Invalid base45 string") from None
