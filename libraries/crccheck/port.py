"""crccheck in Blood: every CRC class, `Crc`, the checksum classes, `find` and `identify`.

`crcs.txt` lists the parameters of the CRC classes, taken from crccheck: names, width, polynomial, first value, reflections
(2 for the input, 1 for the output), final XOR, check value and residue."""
import copy as _copy
import pathlib

import mor_ffi

_lib = mor_ffi.Library("crccheck")
_crc = _lib.scalar("crccheck_crc", "[u8] u64 u64 u64 u64", "u64")
_crc_wide = _lib.scalar("crccheck_crc_wide", "[u8] u64 u64 u64 u64 u64 u64 mut[u64]")
_sum = _lib.scalar("crccheck_sum", "[u8] u64 u64 bool bool", "u64")
_LOW = 2**64 - 1


class CrccheckError(Exception):
    pass


def _bytes(data):
    if isinstance(data, bytes):
        return data
    if isinstance(data, (int, str)):
        raise TypeError("the data must be bytes or a list of numbers")
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    data = list(data)
    if not all(isinstance(x, int) for x in data):
        raise TypeError("the data must be bytes or a list of numbers")
    if data and not (0 <= min(data) and max(data) < 256):
        raise mor_ffi.Unsupported("numbers outside 0 to 255")
    return bytes(data)


def _register(data, width, poly, value, flags):
    if width < 1:
        raise ValueError("the width must be positive")
    if width > 128 or not 0 <= poly < 1 << width or not 0 <= value < 1 << width:
        raise mor_ffi.Unsupported("more than 128 bits, or a polynomial or first value that does not fit in the width")
    if width <= 64:
        return _crc(data, len(data), width, poly, value, flags)
    out = mor_ffi.array.array("Q", (0, 0))
    _crc_wide(data, len(data), width, poly >> 64, poly & _LOW, value >> 64, value & _LOW, flags, *mor_ffi.view(out))
    return out[1] << 64 | out[0]


class CrccheckBase:
    _initvalue = 0
    _check_result = None
    _check_data = None
    _width = 0

    def __init__(self, initvalue=None, **kwargs):
        self._value = self._initvalue if initvalue is None else initvalue

    @classmethod
    def initvalue(cls):
        return cls._initvalue

    @classmethod
    def check_result(cls):
        return cls._check_result

    @classmethod
    def check_data(cls):
        return cls._check_data

    @classmethod
    def width(cls):
        return cls._width

    @classmethod
    def bytewidth(cls):
        return (cls._width + 7) // 8

    def reset(self, value=None):
        self._value = self._initvalue if value is None else value
        return self

    def value(self):
        return self._value

    def final(self):
        return self._value

    def finalbytes(self, byteorder="big"):
        return self.final().to_bytes((self._width + 7) // 8, byteorder)

    def finalhex(self, byteorder="big"):
        return self.finalbytes(byteorder).hex()

    @classmethod
    def calc(cls, data, initvalue=None, **kwargs):
        return cls(initvalue, **kwargs).process(data).final()

    @classmethod
    def calchex(cls, data, initvalue=None, byteorder="big", **kwargs):
        return cls(initvalue, **kwargs).process(data).finalhex(byteorder)

    @classmethod
    def calcbytes(cls, data, initvalue=None, byteorder="big", **kwargs):
        return cls(initvalue, **kwargs).process(data).finalbytes(byteorder)

    def copy(self):
        return _copy.copy(self)


class CrcBase(CrccheckBase):
    _poly = 0
    _reflect_input = False
    _reflect_output = False
    _xor_output = 0
    _check_data = bytearray(b"123456789")
    _residue = None

    @classmethod
    def poly(cls):
        return cls._poly

    @classmethod
    def reflect_input(cls):
        return cls._reflect_input

    @classmethod
    def reflect_output(cls):
        return cls._reflect_output

    @classmethod
    def xor_output(cls):
        return cls._xor_output

    @classmethod
    def residue(cls):
        return cls._residue

    def process(self, data):
        self._value = _register(_bytes(data), self._width, self._poly, self._value, 2 if self._reflect_input else 0)
        return self

    def final(self):
        value = self._value
        if self._reflect_output:
            value = _register(b"", self._width, 0, value, 1)
        return value ^ self._xor_output

    @classmethod
    def calc(cls, data, initvalue=None, **kwargs):
        value = cls._initvalue if initvalue is None else initvalue
        return _register(_bytes(data), cls._width, cls._poly, value, cls._flags) ^ cls._xor_output

    @classmethod
    def selftest(cls, data=None, expectedresult=None, **kwargs):
        if data is None:
            data, expectedresult = cls._check_data, cls._check_result
        if cls.calc(data, **kwargs) != expectedresult:
            raise CrccheckError(f"{cls.__name__}: another result than expected")


class Crc(CrcBase):
    """A CRC with parameters of your own."""

    def __init__(self, width, poly, initvalue=0, reflect_input=False, reflect_output=False, xor_output=0, check_result=0, residue=0):
        self._value = initvalue
        self._initvalue = int(initvalue)
        self._width = int(width)
        self._poly = int(poly)
        self._reflect_input = bool(reflect_input)
        self._reflect_output = bool(reflect_output)
        self._xor_output = int(xor_output)
        self._check_result = int(check_result) if check_result is not None else None
        self._residue = int(residue) if residue is not None else None

    # As in the original, these start from the value of the constructor and ignore `initvalue`.
    def calc(self, data, initvalue=None, **kwargs):
        return self.reset().process(data).final()

    def calchex(self, data, initvalue=None, byteorder="big", **kwargs):
        return self.reset().process(data).finalhex(byteorder)

    def calcbytes(self, data, initvalue=None, byteorder="big", **kwargs):
        return self.reset().process(data).finalbytes(byteorder)

    def selftest(self, data=None, expectedresult=None, **kwargs):
        if data is None:
            data, expectedresult = self._check_data, self._check_result
        if self.calc(data) != expectedresult:
            raise CrccheckError("another result than expected")


def _load():
    classes = []
    for line in pathlib.Path(__file__).with_name("crcs.txt").read_text("ascii").splitlines():
        names, width, poly, initvalue, flags, xor, check, residue, *base = line.split()
        flags = int(flags)
        fields = {"_width": int(width), "_poly": int(poly, 16), "_initvalue": int(initvalue, 16), "_flags": flags,
                  "_reflect_input": flags >= 2, "_reflect_output": flags % 2 == 1, "_xor_output": int(xor, 16),
                  "_check_result": int(check, 16), "_residue": None if residue == "-" else int(residue, 16)}
        names = names.split(",")
        cls = type(names[0], (CrcBase,), fields)
        for name in names:
            globals()[name] = cls
        if not base:
            classes.append(cls)
    return tuple(classes)


ALLCRCCLASSES = _load()


def find(classes=None, width=None, poly=None, initvalue=None, reflect_input=None, reflect_output=None, xor_output=None,
         check_result=None, residue=None):
    wanted = {"_width": width, "_poly": poly, "_initvalue": initvalue, "_reflect_input": reflect_input,
              "_reflect_output": reflect_output, "_xor_output": xor_output, "_check_result": check_result, "_residue": residue}
    wanted = {k: v for k, v in wanted.items() if v is not None}
    return [c for c in (ALLCRCCLASSES if classes is None else classes) if all(getattr(c, k) == v for k, v in wanted.items())]


def identify(data, crc, width=None, classes=None, one=True):
    data = _bytes(data)
    found = []
    for cls in ALLCRCCLASSES if classes is None else classes:
        if (width is None or cls._width == width) and cls().calc(data) == crc:
            if one:
                return cls
            found.append(cls)
    return None if one else found


class ChecksumBase(CrccheckBase):
    _check_data = (0xDE, 0xAD, 0xBE, 0xEF, 0xAA, 0x55, 0xC2, 0x8C)
    _check_result_littleendian = None
    _mask = 0
    _xor = False

    def __init__(self, initvalue=0, byteorder="big"):
        super().__init__(initvalue)
        self._byteorder = byteorder

    @classmethod
    def mask(cls):
        return cls._mask

    @classmethod
    def check_result(cls, byteorder="big"):
        return cls._check_result if byteorder == "big" else cls._check_result_littleendian

    def process(self, data):
        if self._width > 64 or not 0 <= self._value <= self._mask:
            raise mor_ffi.Unsupported("more than 64 bits, or a first value that does not fit in the width")
        data = _bytes(data)
        self._value = _sum(data, len(data), self._width // 8, self._value, self._byteorder == "big", self._xor)
        return self

    @classmethod
    def selftest(cls, data=None, expectedresult=None, byteorder="big"):
        data = cls._check_data if data is None else data
        expected = cls.check_result(byteorder) if expectedresult is None else expectedresult
        if cls.calc(data, byteorder=byteorder) != expected:
            raise CrccheckError("another result than expected")


class ChecksumXorBase(ChecksumBase):
    _xor = True


def _sums(base, stem, results):
    for width, (big, little) in zip((8, 16, 32), results):
        yield type(f"{stem}{width}", (base,), {"_width": width, "_mask": (1 << width) - 1, "_check_result": big,
                                                "_check_result_littleendian": little})


Checksum8, Checksum16, Checksum32 = _sums(ChecksumBase, "Checksum", ((0x85, 0x85), (0x0A7D, 0x8008), (0x8903817B, 0x7C810388)))
ChecksumXor8, ChecksumXor16, ChecksumXor32 = _sums(ChecksumXorBase, "ChecksumXor",
                                                   ((0x93, 0x93), (0x089B, 0x9B08), (0x74F87C63, 0x637CF874)))
ALLCHECKSUMCLASSES = (Checksum8, Checksum16, Checksum32, ChecksumXor8, ChecksumXor16, ChecksumXor32)


class Checksum(ChecksumBase):
    def __init__(self, width, initvalue=0, byteorder="big"):
        super().__init__(initvalue, byteorder)
        width = int(width)
        if width <= 0 or width % 8:
            raise ValueError("width must be positive and a multiple of 8")
        self._width = width
        self._mask = (1 << width) - 1


class ChecksumXor(Checksum):
    _xor = True
