"""hpack in Blood: `Encoder`, `Decoder` and the Huffman code.

The dynamic table is kept as bytes in the Python object, and goes to Blood and back with each call.
"""
import array
import ctypes
import struct

import mor_ffi

_lib = mor_ffi.Library("hpack")
_encode = _lib.bytes_out("hpack_encode", "[u8] [u32] [u8] [u32] bool", lambda n: n * 2 + 8192)
_decode = _lib.function("hpack_decode", "[u8] [u8] u64 u64 mut[u8]")
_resize = _lib.bytes_out("hpack_resize", "[u8] u32", lambda n: n)
_huffman_encode = _lib.bytes_out("hpack_huffman_encode", "[u8]", lambda n: n * 4 + 8)
_huffman_decode = _lib.bytes_out("hpack_huffman_decode", "[u8]", lambda n: n * 2 + 8)
_LARGEST = 1 << 30
_new = tuple.__new__


class HPACKError(Exception):
    pass


class HPACKDecodingError(HPACKError):
    pass


class InvalidTableIndexError(HPACKDecodingError):
    pass


class InvalidTableIndex(InvalidTableIndexError):
    pass


class OversizedHeaderListError(HPACKDecodingError):
    pass


class InvalidTableSizeError(HPACKDecodingError):
    pass


_ERRORS = {-1: (HPACKDecodingError, "The header block is not valid"),
           -3: (InvalidTableIndex, "Invalid table index"),
           -4: (InvalidTableSizeError, "The table size is above the allowed size"),
           -5: (OversizedHeaderListError, "The header list is too large")}


class HeaderTuple(tuple):
    __slots__ = ()
    indexable = True

    def __new__(cls, *args):
        return tuple.__new__(cls, args)


class NeverIndexedHeaderTuple(HeaderTuple):
    __slots__ = ()
    indexable = False


def huffman_encode(data):
    """The same as `HuffmanEncoder(REQUEST_CODES, REQUEST_CODES_LENGTH).encode`."""
    return _huffman_encode(bytes(data)) if data else b""


def decode_huffman(huffman_string):
    if not huffman_string:
        return b""
    try:
        return _huffman_decode(bytes(huffman_string))
    except ValueError:
        raise HPACKDecodingError("Invalid Huffman string") from None


class _Table:
    def __init__(self):
        self._size = 4096
        self._state = struct.pack("<I", 4096)

    def _set_size(self, value):
        value = int(value)
        if not 0 <= value <= _LARGEST:
            raise mor_ffi.Unsupported("a table size below 0 or above 2**30")
        self._state = _resize(self._state, value)
        changed = value != self._size
        self._size = value
        return changed


def _to_bytes(value):
    if type(value) is bytes:
        return value
    return (value if type(value) is str else str(value)).encode("utf-8")


class Encoder(_Table):
    def __init__(self):
        super().__init__()
        self._resized = False
        self.table_size_changes = []

    @property
    def header_table_size(self):
        return self._size

    @header_table_size.setter
    def header_table_size(self, value):
        self._resized = self._set_size(value)
        if self._resized:
            self.table_size_changes.append(value)

    def encode(self, headers, huffman=True):
        if isinstance(headers, dict):
            headers = [(k, headers[k]) for k in sorted(headers, key=lambda k: not _to_bytes(k).startswith(b":"))]
        parts, sizes = [], array.array("I")
        for h in headers:
            if isinstance(h, HeaderTuple):
                sensitive = not h.indexable
            else:
                sensitive = len(h) > 2 and bool(h[2])
            name, value = _to_bytes(h[0]), _to_bytes(h[1])
            parts += (name, value)
            sizes.extend((len(name), len(value), sensitive))
        changes = array.array("I", self.table_size_changes if self._resized else ())
        r = _encode(b"".join(parts), *sizes.buffer_info(), self._state, len(self._state), *changes.buffer_info(),
                    bool(huffman))
        if self._resized:
            self._resized = False
            self.table_size_changes = []
        end = 4 + int.from_bytes(r[:4], "little")
        self._state = r[4:end]
        return r[end:]


class Decoder(_Table):
    def __init__(self, max_header_list_size=2 ** 16):
        super().__init__()
        self.max_header_list_size = max_header_list_size
        self.max_allowed_table_size = 4096
        self._failed = False

    @property
    def header_table_size(self):
        return self._size

    @header_table_size.setter
    def header_table_size(self, value):
        self._set_size(value)

    def decode(self, data, raw=False):
        if self._failed:
            raise mor_ffi.Unsupported("a decoder cannot go on after an error")
        if self.max_header_list_size < 0 or not 0 <= self.max_allowed_table_size <= _LARGEST:
            raise mor_ffi.Unsupported("negative limits, or a table above 2**30 bytes")
        if type(data) is not bytes:
            data = bytes(memoryview(data))
        r = self._call(data)
        end = 4 + int.from_bytes(r[:4], "little")
        self._state = r[4:end]
        self._size = int.from_bytes(r[4:8], "little")
        count = int.from_bytes(r[end:end + 4], "little")
        at = end + 4 + 8 * count
        headers = []
        sizes = iter(struct.unpack_from(f"<{2 * count}I", r, end + 4))
        try:
            for name, value in zip(sizes, sizes):
                kind = HeaderTuple
                if value >> 31:
                    kind = NeverIndexedHeaderTuple
                    value &= 0x7FFFFFFF
                middle = at + name
                stop = middle + value
                if raw:
                    headers.append(_new(kind, (r[at:middle], r[middle:stop])))
                else:
                    headers.append(_new(kind, (r[at:middle].decode("utf-8"), r[middle:stop].decode("utf-8"))))
                at = stop
        except UnicodeDecodeError:
            raise HPACKDecodingError("Unable to decode headers as UTF-8") from None
        return headers

    def _call(self, data):
        cap = 4 * len(data) + 2 * len(self._state) + 1024
        while True:
            out = (ctypes.c_char * cap)()
            n = _decode(data, len(data), self._state, len(self._state), self.max_allowed_table_size,
                        min(self.max_header_list_size, 1 << 40), out, cap)
            if n < 0:
                self._failed = True
                kind, text = _ERRORS[n]
                raise kind(text)
            if n == 0:
                _lib.check()
            if n <= cap:
                return ctypes.string_at(out, n)
            cap = n
