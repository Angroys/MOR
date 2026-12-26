"""cobs in Blood: `cobs.encode`, `cobs.decode`, `cobsr.encode` and `cobsr.decode`."""
import mor_ffi

_lib = mor_ffi.Library("cobs")
_encode = _lib.bytes_out("cobs_encode", "[u8] bool", lambda n: n + n // 254 + 1)
_decode = _lib.bytes_out("cobs_decode", "[u8] bool", lambda n: n)


class DecodeError(Exception):
    pass


def _bytes(data):
    if type(data) is bytes:
        return data
    if isinstance(data, str):
        raise TypeError("Unicode-objects must be encoded as bytes first")
    view = memoryview(data)
    if view.ndim > 1 or view.itemsize > 1:
        raise BufferError("object must be a single-dimension buffer of bytes.")
    return bytes(view)


class _Codec:
    def __init__(self, reduced):
        self._reduced = reduced

    DecodeError = DecodeError

    def encode(self, in_bytes):
        return _encode(_bytes(in_bytes), self._reduced)

    def decode(self, in_bytes):
        try:
            return _decode(_bytes(in_bytes), self._reduced)
        except ValueError as e:
            raise DecodeError(str(e)) from None

    @staticmethod
    def encoding_overhead(source_len):
        return 1 if source_len == 0 else (source_len + 253) // 254

    @staticmethod
    def max_encoded_length(source_len):
        return source_len + _Codec.encoding_overhead(source_len)


cobs = _Codec(False)
cobsr = _Codec(True)
