"""Small ctypes bridge between Python and the Blood libraries in this folder.

Every port is one shared library. Its functions follow one convention:

- `[u8]`, `[u32]`, `[i64]`, `[f64]` ... parameters are a pointer and a length.
- A function that fills a buffer returns the length it needs as i64. If that is more than the buffer holds, it is called
  again with a larger one.
- -1 means that the input is invalid, and becomes a ValueError. -2 means that the input is fine for the original but not
  covered by the port, and becomes Unsupported.
- A trap in Blood returns 0, so a 0 is always checked and becomes a BloodTrap.
"""
import array
import ctypes
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "target" / "libraries"
SUFFIX = {"darwin": "dylib", "win32": "dll"}.get(sys.platform, "so")
_CTYPES = {"u8": ctypes.c_uint8, "u32": ctypes.c_uint32, "i32": ctypes.c_int32, "u64": ctypes.c_uint64,
           "i64": ctypes.c_int64, "f64": ctypes.c_double, "bool": ctypes.c_bool}
_CODES = {"B": "u8", "I": "u32", "i": "i32", "Q": "u64", "q": "i64", "d": "f64"}
_PTR = ctypes.c_void_p
_SIZE = ctypes.c_size_t


class BloodTrap(RuntimeError):
    """The Blood code stopped on a failed check, such as an overflow or an index out of range."""


class Unsupported(NotImplementedError):
    """The original accepts this input, but the port does not cover it."""


def refuse(symbol, code):
    if code == -2:
        raise Unsupported(f"{symbol} does not cover this input")
    raise ValueError(f"{symbol} refused the input (code {code})")


def prefix(name):
    return "mor_" + "".join(c if c.isalnum() else "_" for c in name.lower())


def library_path(name):
    return OUT / f"lib{prefix(name)}.{SUFFIX}"


class Library:
    def __init__(self, name):
        path = library_path(name)
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing. Build it with: python3 libraries/run.py build {name}")
        self._dll = ctypes.CDLL(str(path))
        self._code = getattr(self._dll, prefix(name) + "_last_trap_code")
        self._code.restype = ctypes.c_uint32
        self._msg = getattr(self._dll, prefix(name) + "_last_trap_msg")
        self._msg.restype = ctypes.c_char_p

    def check(self):
        """Raises if the last call on this thread trapped."""
        if self._code():
            raise BloodTrap((self._msg() or b"unknown trap").decode("utf-8", "replace"))

    def function(self, symbol, params, result="i64"):
        """Declares a function. `params` is text such as "[u8] u64 mut[f64]". The caller passes pointer and length
        for each slice, which `view` makes from bytes, array.array or a NumPy array."""
        f = getattr(self._dll, symbol)
        types = []
        for p in params.split():
            types += [_PTR, _SIZE] if "[" in p else [_CTYPES[p]]
        f.argtypes = types
        f.restype = _CTYPES[result] if result else None
        return f

    def scalar(self, symbol, params, result="i64"):
        """A function that returns one number. Checks for traps when it is 0."""
        f = self.function(symbol, params, result)
        check = self.check

        def call(*args):
            r = f(*args)
            if not r:
                check()
            return r
        return call

    def bytes_out(self, symbol, params, grow=lambda n: n * 2 + 64):
        """A function whose last two arguments are an output buffer. Returns bytes. The first argument is bytes and
        decides the first buffer size through `grow`."""
        f = self.function(symbol, params + " mut[u8]")
        check = self.check
        size = 4096
        spare = [ctypes.create_string_buffer(size)]  # reused, because a new buffer costs more than a short call

        def call(data, *args):
            cap = grow(len(data))
            out = None
            if cap <= size:
                cap = size
                try:
                    out = spare.pop()  # another thread may have it
                except IndexError:
                    pass
            while True:
                if out is None:
                    out = (ctypes.c_char * cap)()
                n = f(data, len(data), *args, out, cap)
                if n <= cap:
                    result = out[:n] if n > 0 else b""
                    if cap == size and not spare:
                        spare.append(out)
                    if n < 0:
                        refuse(symbol, n)
                    if not n:
                        check()
                    return result
                cap, out = n, None
        return call


def view(a):
    """(pointer, length) of bytes, array.array or a contiguous NumPy array. Keep `a` alive during the call."""
    if isinstance(a, bytes):
        return a, len(a)
    if isinstance(a, array.array):
        p, n = a.buffer_info()
        return p, n
    if not a.flags["C_CONTIGUOUS"]:
        raise ValueError("the array must be contiguous")
    return a.ctypes.data, a.size


def load(name):
    """The Python module of a port: `load("base58").b58encode(b"hi")`."""
    key = "mor_port_" + prefix(name)
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, HERE / name / "port.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            del sys.modules[key]
            raise
    return sys.modules[key]
