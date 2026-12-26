"""pypng in Blood: `Reader` with `read`, `read_flat`, `preamble`, `chunk`, `chunks` and `palette`.

Python reads the chunks and decompresses them with zlib, as in the original. Blood undoes the filters and the interlacing
and unpacks the values."""
import array
import collections
import io
import struct
import warnings
import zlib

import mor_ffi

_lib = mor_ffi.Library("pypng")
_decode = _lib.function("pypng_decode", "[u8] u64 u64 u64 u64 bool mut[u8]")
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
Resolution = collections.namedtuple("_Resolution", "x y unit_is_meter")


class Error(Exception):
    pass


class FormatError(Error):
    pass


class ProtocolError(Error):
    pass


class ChunkError(FormatError):
    pass


class Reader:
    def __init__(self, _guess=None, filename=None, file=None, bytes=None):
        if sum(v is not None for v in (_guess, filename, file, bytes)) != 1:
            raise TypeError("Reader() takes exactly 1 argument")
        if isinstance(_guess, array.array):
            bytes = _guess
        elif isinstance(_guess, str):
            filename = _guess
        elif hasattr(_guess, "read"):
            file = _guess
        if bytes is not None:
            self.file = io.BytesIO(bytes)
        elif filename is not None:
            self.file = open(filename, "rb")
        elif file is not None:
            self.file = file
        else:
            raise ProtocolError("expecting filename, file or bytes array")
        self.signature = self.transparent = self.atchunk = None

    def _not_covered(self, *args, **kwargs):
        raise mor_ffi.Unsupported("only read and read_flat are covered, without conversion")

    asDirect = asRGB = asRGBA = asRGB8 = asRGBA8 = _not_covered

    def validate_signature(self):
        if self.signature:
            return
        self.signature = self.file.read(8)
        if not self.signature:
            raise EOFError("End of PNG stream.")
        if self.signature != _SIGNATURE:
            raise FormatError("PNG file has invalid signature.")

    def _chunk_len_type(self):
        head = self.file.read(8)
        if not head:
            return None
        if len(head) != 8:
            raise FormatError("End of file whilst reading chunk length and type.")
        length, kind = struct.unpack("!I4s", head)
        if length > 2**31 - 1:
            raise FormatError(f"Chunk {kind} is too large: {length}.")
        if not kind.isalpha():
            raise FormatError(f"Chunk {list(kind)!r} has invalid Chunk Type.")
        return length, kind

    def chunk(self, lenient=False):
        self.validate_signature()
        at = self.atchunk or self._chunk_len_type()
        if not at:
            raise ChunkError("No more chunks.")
        self.atchunk = None
        length, kind = at
        data, checksum = self.file.read(length), self.file.read(4)
        if len(data) != length or len(checksum) != 4:
            raise ChunkError(f"Chunk {kind} too short.")
        found, right = struct.unpack("!I", checksum)[0], zlib.crc32(data, zlib.crc32(kind))
        if found != right:
            message = f"Checksum error in {kind.decode()} chunk: 0x{found:08X} != 0x{right:08X}."
            if not lenient:
                raise ChunkError(message)
            warnings.warn(message, RuntimeWarning)
        return kind, data

    def chunks(self):
        kind = None
        while kind != b"IEND":
            kind, data = self.chunk()
            yield kind, data

    def preamble(self, lenient=False):
        self.validate_signature()
        while True:
            self.atchunk = self.atchunk or self._chunk_len_type()
            if self.atchunk is None:
                raise FormatError("This PNG file has no IDAT chunks.")
            if self.atchunk[1] == b"IDAT":
                return
            kind, data = self.chunk(lenient=lenient)
            process = getattr(self, "_process_" + kind.decode(), None)
            if process:
                process(data)

    def _process_IHDR(self, data):
        if len(data) != 13:
            raise FormatError("IHDR chunk has incorrect length.")
        (self.width, self.height, self.bitdepth, self.color_type, self.compression, self.filter,
         self.interlace) = struct.unpack("!2I5B", data)
        depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
        if self.bitdepth not in depths.get(self.color_type, ()):
            raise FormatError(f"Illegal bit depth ({self.bitdepth}) or colour type ({self.color_type}).")
        if self.compression or self.filter or self.interlace > 1:
            raise FormatError("Unknown compression, filter or interlace method.")
        self.colormap = bool(self.color_type & 1)
        self.greyscale = not self.color_type & 2
        self.alpha = bool(self.color_type & 4)
        self.color_planes = 1 if self.greyscale or self.colormap else 3
        self.planes = self.color_planes + self.alpha
        self.plte = self.trns = self.sbit = None

    def _process_PLTE(self, data):
        if self.plte:
            warnings.warn("Multiple PLTE chunks present.")
        self.plte = data
        if len(data) % 3 or not data or len(data) > 2**self.bitdepth * 3:
            raise FormatError("PLTE chunk has a wrong length.")

    def _unpack(self, form, data, name):
        try:
            return struct.unpack(form, data)
        except struct.error:
            raise FormatError(f"{name} chunk has incorrect length.") from None

    def _process_bKGD(self, data):
        if self.colormap and not self.plte:
            warnings.warn("PLTE chunk is required before bKGD chunk.")
        self.background = self._unpack("B" if self.colormap else f"!{self.color_planes}H", data, "bKGD")

    def _process_tRNS(self, data):
        self.trns = data
        if self.colormap:
            if not self.plte:
                warnings.warn("PLTE chunk is required before tRNS chunk.")
            elif len(data) > len(self.plte) / 3:
                raise FormatError("tRNS chunk is too long.")
        elif self.alpha:
            raise FormatError(f"tRNS chunk is not valid with colour type {self.color_type}.")
        else:
            self.transparent = self._unpack(f"!{self.color_planes}H", data, "tRNS")

    def _process_gAMA(self, data):
        self.gamma = self._unpack("!L", data, "gAMA")[0] / 100000.0

    def _process_sBIT(self, data):
        self.sbit = data
        if len(data) != (3 if self.colormap else self.planes):
            raise FormatError("sBIT chunk has incorrect length.")

    def _process_pHYs(self, data):
        self.phys = data
        self.x_pixels_per_unit, self.y_pixels_per_unit, unit = self._unpack("!LLB", data, "pHYs")
        self.unit_is_meter = bool(unit)

    def _values(self, lenient):
        """All values as one bytearray or array.array("H")."""
        unzip, raw = zlib.decompressobj(), []
        while True:
            kind, data = self.chunk(lenient=lenient)
            if kind == b"IEND":
                break
            if kind == b"IDAT":
                if self.colormap and not self.plte:
                    warnings.warn("PLTE chunk is required before IDAT chunk")
                raw.append(unzip.decompress(data))
        raw.append(unzip.flush())
        raw = b"".join(raw)
        rows = self.height
        if self.interlace and not self.width:
            raise ValueError("an interlaced image has no width")
        if not self.interlace:
            rows = len(raw) // ((self.width * self.planes * self.bitdepth + 7) // 8 + 1)
        out = bytearray(rows * self.width * self.planes * (2 if self.bitdepth == 16 else 1))
        n = _decode(raw, len(raw), self.width, self.height, self.bitdepth, self.planes, bool(self.interlace),
                    (mor_ffi.ctypes.c_char * len(out)).from_buffer(out), len(out))
        if n <= 0:
            _lib.check()
            if n == -1:
                raise FormatError("Wrong size or filter in the decompressed IDAT chunk.")
            mor_ffi.refuse("pypng_decode", n)
        return rows, array.array("H", bytes(out)) if self.bitdepth == 16 else out

    def _read(self, lenient):
        self.preamble(lenient=lenient)
        rows, values = self._values(lenient)
        info = {k: getattr(self, k) for k in ("greyscale", "alpha", "planes", "bitdepth", "interlace")}
        info["size"] = self.width, self.height
        for k in ("gamma", "transparent", "background"):
            if getattr(self, k, None) is not None:
                info[k] = getattr(self, k)
        if getattr(self, "x_pixels_per_unit", None):
            info["physical"] = Resolution(self.x_pixels_per_unit, self.y_pixels_per_unit, self.unit_is_meter)
        if self.plte:
            info["palette"] = self.palette()
        return rows, values, info

    def read(self, lenient=False):
        count, values, info = self._read(lenient)
        n = self.width * self.planes
        rows = (values[y * n:(y + 1) * n] for y in range(count))
        if self.interlace and self.bitdepth < 16:
            rows = (array.array("B", row) for row in rows)
        return self.width, self.height, rows, info

    def read_flat(self):
        _, values, info = self._read(False)
        return self.width, self.height, values if self.bitdepth == 16 else array.array("B", values), info

    def palette(self, alpha="natural"):
        if not self.plte:
            raise FormatError("Required PLTE chunk is missing in colour type 3 image.")
        colors = [tuple(self.plte[i:i + 3]) for i in range(0, len(self.plte), 3)]
        if self.trns or alpha == "force":
            trns = self.trns or b""
            colors = [c + (trns[i] if i < len(trns) else 255,) for i, c in enumerate(colors)]
        return colors
