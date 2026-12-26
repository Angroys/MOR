"""hexdump in Blood: `hexdump`, `dumpgen`, `dump`, `restore` and `dehex`."""
import mor_ffi

_lib = mor_ffi.Library("hexdump")
_lines = _lib.bytes_out("hexdump_lines", "[u8]", lambda n: n * 5 + 80)
_dump = _lib.bytes_out("hexdump_dump", "[u8] [u8] u64", lambda n: n * 3 + 16)
_dehex = _lib.function("hexdump_dehex", "[u32] mut[u8]")
_restore = _lib.function("hexdump_restore", "[u32] mut[u8]")


def _bytes(data):
    if type(data) is bytes:
        return data
    view = memoryview(data)
    if view.itemsize != 1:
        raise mor_ffi.Unsupported("only sequences of single bytes are covered")
    return view.tobytes()


def _read(f):
    """The rest of a file. A short read in the middle would make a short line."""
    parts, short = [], False
    while len(part := f.read(16)):
        if short:
            raise mor_ffi.Unsupported("the file returned less than 16 bytes before its end")
        short = len(part) != 16
        parts.append(part)
    return b"".join(parts)


def _points(call, text):
    data = text.encode("utf-32-le", "surrogatepass")
    size = len(text) // 2 + 1
    out = (mor_ffi.ctypes.c_char * size)()
    n = call(data, len(text), out, size)
    if n < 0:
        raise ValueError("this is not a hex dump")
    if not n:
        _lib.check()
    return out[:n]


def dehex(hextext):
    if not isinstance(hextext, str):
        raise TypeError("fromhex() argument must be str")
    return _points(_dehex, hextext)


def dump(binary, size=2, sep=" "):
    if size < 0:
        raise mor_ffi.Unsupported("a negative size")
    if size == 0:
        raise ZeroDivisionError("integer division or modulo by zero")
    sep = sep.encode("utf-8", "surrogatepass")
    return _dump(_bytes(binary), sep, len(sep), size).decode("utf-8", "surrogatepass")


def _text(data):
    return _lines(_read(data) if hasattr(data, "read") else _bytes(data)).decode("ascii")


def dumpgen(data):
    text = _text(data)
    if text:
        yield from text.split("\n")


def hexdump(data, result="print"):
    if type(data) == str:
        raise TypeError("Abstract unicode data (expected bytes sequence)")
    if result == "generator":
        return dumpgen(data)
    if result == "return":
        return _text(data)
    if result != "print":
        raise ValueError("Unknown value of `result` argument")
    text = _text(data)
    if text:
        print(text)


def restore(dump):
    if type(dump) != str:
        raise TypeError("Invalid data for restore")
    return _points(_restore, dump)
