"""base91 in Blood: `encode` and `decode`."""
import mor_ffi

_lib = mor_ffi.Library("base91")
_encode = _lib.bytes_out("base91_encode", "[u8]")
_decode = _lib.bytes_out("base91_decode", "[u8]")


def encode(bindata):
    if not isinstance(bindata, (bytes, bytearray)):
        if isinstance(bindata, memoryview):
            raise mor_ffi.Unsupported("memoryview")
        if isinstance(bindata, (str, list, tuple)) and not bindata:
            return ""
        raise TypeError("a bytes-like object is required")
    return _encode(bytes(bindata)).decode("ascii")


def decode(encoded_str):
    if not isinstance(encoded_str, str):
        if isinstance(encoded_str, (int, float)) or encoded_str is None:
            raise TypeError("text is required")
        raise mor_ffi.Unsupported("only text")
    # Characters outside ASCII are skipped, so any byte above 127 will do for them.
    return bytearray(_decode(encoded_str.encode("utf-8", "surrogatepass")))
