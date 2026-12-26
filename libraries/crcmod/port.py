"""crcmod in Blood: `mkCrcFun`, `Crc` and the predefined checks."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("crcmod")
_tables = _lib.scalar("crcmod_tables", "u64 u64 bool mut[u64]")
_update = _lib.scalar("crcmod_update", "[u8] [u64] u64 bool u64", "u64")
_predefined = _lib.scalar("crcmod_predefined", "[u8] mut[u64]", "bool")


def _verify(poly, init, xor_out):
    bits = poly.bit_length() - 1
    if bits not in (8, 16, 24, 32, 64) or poly < 0:
        raise ValueError("The degree of the polynomial must be 8, 16, 24, 32 or 64")
    mask = (1 << bits) - 1
    return bits, init & mask, xor_out & mask


def _make(poly, bits, init, rev, xor_out):
    tables = (ctypes.c_uint64 * 2048)()
    mask = (1 << bits) - 1
    rev = bool(rev)
    _tables(poly & mask, bits, rev, tables, 2048)

    def crcfun(data, crc=init):
        if type(data) is not bytes:
            if isinstance(data, str):
                raise TypeError("a bytes-like object is required, not 'str'")
            data = bytes(memoryview(data))
        if crc & mask != crc:
            raise mor_ffi.Unsupported("a start value outside the size of the check")
        return xor_out ^ _update(data, len(data), tables, 2048, bits, rev, xor_out ^ crc)

    return crcfun, tables


def mkCrcFun(poly, initCrc=~0, rev=True, xorOut=0):
    bits, init, xor_out = _verify(poly, initCrc, xorOut)
    return _make(poly, bits, init, rev, xor_out)[0]


class Crc:
    def __init__(self, poly, initCrc=~0, rev=True, xorOut=0):
        bits, self.initCrc, self.xorOut = _verify(poly, initCrc, xorOut)
        self.digest_size = bits // 8
        self.poly = poly
        self.reverse = rev
        self._crc, self._tables = _make(poly, bits, self.initCrc, rev, self.xorOut)
        self.crcValue = self.initCrc

    @property
    def table(self):
        shift = 0 if self.reverse else 64 - 8 * self.digest_size
        return [x >> shift for x in self._tables[:256]]

    def new(self, arg=None):
        n = object.__new__(Crc)
        n.__dict__.update(self.__dict__)
        n.crcValue = self.initCrc
        if arg is not None:
            n.update(arg)
        return n

    def copy(self):
        c = self.new()
        c.crcValue = self.crcValue
        return c

    def update(self, data):
        self.crcValue = self._crc(data, self.crcValue)

    def digest(self):
        return self.crcValue.to_bytes(self.digest_size, "big")

    def hexdigest(self):
        return self.digest().hex().upper()

    def __str__(self):
        n = self.digest_size * 2
        return (f"poly = 0x{self.poly:X}\nreverse = {self.reverse}\ninitCrc  = 0x{self.initCrc:0{n}X}\n"
                f"xorOut   = 0x{self.xorOut:0{n}X}\ncrcValue = 0x{self.crcValue:0{n}X}")

    def generateCode(self, *args, **kwargs):
        raise mor_ffi.Unsupported("the port does not write C code")


def _definition(crc_name):
    name = crc_name.lower().replace("-", "").replace(" ", "").removeprefix("crc").encode()
    out = (ctypes.c_uint64 * 5)()
    if not _predefined(name, len(name), out, 5):
        raise KeyError(f"Unkown CRC name '{crc_name}'")
    bits, poly, rev, init, xor_out = out
    return poly | 1 << bits, init, bool(rev), xor_out


def mkPredefinedCrcFun(crc_name):
    return mkCrcFun(*_definition(crc_name))


class PredefinedCrc(Crc):
    def __init__(self, crc_name):
        super().__init__(*_definition(crc_name))
