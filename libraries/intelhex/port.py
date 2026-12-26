"""intelhex in Blood: `IntelHex` with loading, writing and reading memory."""
import array
import struct

import mor_ffi

_lib = mor_ffi.Library("intelhex")
_load = _lib.function("intelhex_load", "[u8] [u8] mut[u32] mut[u8]")
_put = _lib.function("intelhex_put", "[u8] [u8] u64 mut[u8]")
_read = _lib.scalar("intelhex_read", "[u8] i64 u8 mut[u8]")
_write = _lib.function("intelhex_write", "[u8] u8 u32 bool u64 mut[u8]")
_char = mor_ffi.ctypes.c_char


class IntelHexError(Exception):
    pass


class HexReaderError(IntelHexError):
    pass


class HexRecordError(HexReaderError):
    pass


class AddressOverlapError(HexReaderError):
    pass


class EmptyIntelHexError(IntelHexError):
    pass


_PROBLEMS = {1: "invalid record", 2: "wrong record length", 3: "unknown record type", 4: "wrong checksum",
             5: "wrong end-of-file record", 6: "wrong address record", 7: "second start address record"}


def _grow(call, cap):
    """Runs `call(buffer, size)`, again with a larger buffer if it asks for one."""
    while True:
        out = (_char * cap)()
        n = call(out, cap)
        if n <= cap:
            break
        cap = n
    if n == 0:
        _lib.check()
    return n, mor_ffi.ctypes.string_at(out, n) if n > 0 else b""


class IntelHex:
    def __init__(self, source=None):
        self.padding = 0xFF
        self.start_addr = None
        self._image = b""  # blocks in the order of their address: address, length, bytes
        if source is None:
            return
        if isinstance(source, str) or getattr(source, "read", None):
            self.loadhex(source)
        elif isinstance(source, dict):
            self.fromdict(source)
        elif isinstance(source, IntelHex):
            self.padding = source.padding
            self.start_addr = source.start_addr and dict(source.start_addr)
            self._image = source._image
        else:
            raise ValueError("source: bad initializer type")

    def _blocks(self):
        at = 0
        while at < len(self._image):
            address, size = struct.unpack_from("<QQ", self._image, at)
            yield address, at + 16, size
            at += 16 + size

    def _start(self):
        s = self.start_addr
        if not s:
            return 0, 0
        if sorted(s) == ["CS", "IP"]:
            return 3, (s["CS"] & 0xFFFF) << 16 | s["IP"] & 0xFFFF
        if list(s) == ["EIP"]:
            return 5, s["EIP"] & 0xFFFFFFFF
        raise IntelHexError(f"Invalid start address: {s!r}")

    def loadhex(self, fobj):
        if getattr(fobj, "read", None) is None:
            with open(fobj, "r") as f:
                text = f.read()
        else:
            text = fobj.read()
        if not isinstance(text, str):
            raise TypeError("the file must be opened as text")
        data = text.encode("utf-8", "replace")
        start = array.array("I", self._start())
        n, image = _grow(lambda out, cap: _load(data, len(data), self._image, len(self._image), start.buffer_info()[0], 2, out, cap),
                         len(data) + len(self._image) + 64)
        if n == -8:
            raise AddressOverlapError("Hex file has data overlap")
        if n < 0:
            raise HexRecordError(f"Hex file has a problem at line {-n // 16}: {_PROBLEMS[-n % 16]}")
        self._image = image
        kind, value = start
        self.start_addr = {3: {"CS": value >> 16, "IP": value & 0xFFFF}, 5: {"EIP": value}}.get(kind)

    def frombytes(self, bytes, offset=0):
        data = array.array("B", bytes).tobytes()
        if offset < 0:
            raise mor_ffi.Unsupported("a negative address")
        n, image = _grow(lambda out, cap: _put(data, len(data), self._image, len(self._image), offset, out, cap),
                         len(data) + len(self._image) + 64)
        if n < 0:
            raise RuntimeError("the memory image is damaged")
        self._image = image

    def loadbin(self, fobj, offset=0):
        if getattr(fobj, "read", None) is None:
            with open(fobj, "rb") as f:
                self.frombytes(f.read(), offset)
        else:
            self.frombytes(fobj.read(), offset)

    def loadfile(self, fobj, format):
        if format not in ("hex", "bin"):
            raise ValueError(f'format should be either "hex" or "bin"; got {format!r} instead')
        (self.loadhex if format == "hex" else self.loadbin)(fobj)

    fromfile = loadfile

    def fromdict(self, dikt):
        values = dict(dikt)
        start = values.pop("start_addr", None)
        if any(type(k) is not int or k < 0 for k in values):
            raise ValueError("Source dictionary should have only int keys")
        run, first = [], None
        for address in sorted(values):
            if run and address != first + len(run):
                self.frombytes(run, first)
                run = []
            if not run:
                first = address
            run.append(values[address])
        if run:
            self.frombytes(run, first)
        if start is not None:
            self.start_addr = start

    def todict(self):
        result = {a + i: self._image[at + i] for a, at, n in self._blocks() for i in range(n)}
        if self.start_addr:
            result["start_addr"] = self.start_addr
        return result

    def addresses(self):
        return [a + i for a, _, n in self._blocks() for i in range(n)]

    def segments(self):
        return [(a, a + n) for a, _, n in self._blocks()]

    def minaddr(self):
        return struct.unpack_from("<Q", self._image)[0] if self._image else None

    def maxaddr(self):
        last = None
        for address, _, size in self._blocks():
            last = address + size - 1
        return last

    def __len__(self):
        return sum(n for _, _, n in self._blocks())

    def _range(self, start, end, size):
        if start is None and end is None and not self._image:
            raise EmptyIntelHexError("there is no data")
        if size is not None:
            if start is not None and end is not None:
                raise ValueError("tobinarray: you can't use start,end and size arguments in the same time")
            if start is None and end is None:
                start = self.minaddr()
            if start is not None:
                return start, start + size - 1
            if end - size + 1 < 0:
                raise ValueError(f"tobinarray: invalid size ({size}) for given end address ({end})")
            return end - size + 1, end
        start = self.minaddr() if start is None else start
        end = self.maxaddr() if end is None else end
        return min(start, end), max(start, end)

    def tobinstr(self, start=None, end=None, *, size=None):
        if not self._image and (start is None or end is None):
            return b""
        if size is not None and size <= 0:
            raise ValueError("tobinarray: wrong value for size")
        start, end = self._range(start, end, size)
        count = end - start + 1
        out = (_char * count)()
        _read(self._image, len(self._image), start, self.padding, out, count)
        return out.raw

    def tobinarray(self, start=None, end=None, *, size=None):
        return array.array("B", self.tobinstr(start, end, size=size))

    def tobinfile(self, fobj, start=None, end=None, *, size=None):
        data = self.tobinstr(start, end, size=size)
        if getattr(fobj, "write", None) is None:
            with open(fobj, "wb") as f:
                f.write(data)
        else:
            fobj.write(data)

    def write_hex_file(self, f, write_start_addr=True, eolstyle="native", byte_count=16):
        if byte_count > 255 or byte_count < 1:
            raise ValueError(f"wrong byte_count value: {byte_count}")
        if eolstyle not in ("native", "CRLF"):
            raise ValueError(f"wrong eolstyle {eolstyle!r}")
        crlf = eolstyle == "CRLF" and mor_ffi.sys.platform != "win32"
        kind, value = self._start() if write_start_addr else (0, 0)
        n, text = _grow(lambda out, cap: _write(self._image, len(self._image), kind, value, crlf, byte_count, out, cap),
                        len(self._image) * 3 + 256)
        if n < 0:
            raise OverflowError("an address does not fit in 32 bits")
        text = text.decode("ascii")
        if getattr(f, "write", None) is None:
            with open(f, "w") as file:
                file.write(text)
        else:
            f.write(text)
