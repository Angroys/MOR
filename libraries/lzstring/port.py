"""lzstring in Blood: the class `LZString`."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("lzstring")
_compress = _lib.function("lzstring_compress", "[u32] u32 u32 mut[u32]")
_raw64 = _lib.function("lzstring_compress64", "[u32] bool mut[u8]")
_decompress = _lib.function("lzstring_decompress", "[u32] mut[u32]")
_decompress64 = _lib.function("lzstring_decompress64", "[u32] bool mut[u32]")


def _points(text):
    return text.encode("utf-32-le", "surrogatepass")


def _text(f, cap, *args):
    """Calls `f` with a buffer for code points. Returns the text, or None if the original returns None."""
    while True:
        out = (ctypes.c_uint32 * cap)()
        n = f(*args, out, cap)
        if n == -3:
            return None
        if n < 0:
            mor_ffi.refuse("lzstring", n)
        if n == 0:
            _lib.check()
        if n <= cap:
            return ctypes.string_at(out, n * 4).decode("utf-32-le", "surrogatepass")
        cap = n


class LZString:
    @staticmethod
    def compress(uncompressed):
        if uncompressed is None:
            return ""
        return _text(_compress, len(uncompressed) + 16, _points(uncompressed), len(uncompressed), 16, 0)

    @staticmethod
    def compressToUTF16(uncompressed):
        if uncompressed is None:
            return ""
        return _text(_compress, len(uncompressed) + 16, _points(uncompressed), len(uncompressed), 15, 32) + " "

    @staticmethod
    def compressToBase64(uncompressed):
        if uncompressed is None:
            return ""
        return _pack64(uncompressed, False)

    @staticmethod
    def compressToEncodedURIComponent(uncompressed):
        if uncompressed is None:
            return ""
        return _pack64(uncompressed, True)

    @staticmethod
    def decompress(compressed):
        if not compressed:
            return "" if compressed is None else None
        return _text(_decompress, len(compressed) * 4 + 64, _points(compressed), len(compressed))

    @staticmethod
    def decompressFromUTF16(compressed):
        if not compressed:
            return "" if compressed is None else None
        # lzstring 1.0.4 subtracts a number from a str here, so it fails for every text.
        raise TypeError("decompressFromUTF16 does not work in lzstring 1.0.4")

    @staticmethod
    def decompressFromBase64(compressed):
        if not compressed:
            return "" if compressed is None else None
        return _text(_decompress64, len(compressed) * 4 + 64, _points(compressed), len(compressed), False)

    @staticmethod
    def decompressFromEncodedURIComponent(compressed):
        if not compressed:
            return "" if compressed is None else None
        return _text(_decompress64, len(compressed) * 4 + 64, _points(compressed.replace(" ", "+")), len(compressed), True)


def _pack64(text, uri):
    data = _points(text)
    size = len(text)
    cap = size * 3 + 16
    while True:
        out = (ctypes.c_char * cap)()
        n = _raw64(data, size, uri, out, cap)
        if n == 0:
            _lib.check()
        if n <= cap:
            return ctypes.string_at(out, n).decode("ascii")
        cap = n
