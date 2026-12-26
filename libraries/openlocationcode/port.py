"""openlocationcode in Blood: plus codes for places."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("openlocationcode")
_kind = _lib.scalar("openlocationcode_kind", "[u8]")
_encode = _lib.scalar("openlocationcode_encode", "f64 f64 i64 mut[u8]")
_decode = _lib.scalar("openlocationcode_decode", "[u8] mut[f64]")
_recover = _lib.scalar("openlocationcode_recover", "[u8] f64 f64 mut[u8]")
_shorten = _lib.scalar("openlocationcode_shorten", "[u8] f64 f64 mut[u8]")
_f64x6 = ctypes.c_double * 6
_text = ctypes.c_char * 32


class CodeArea:
    def __init__(self, latitudeLo, longitudeLo, latitudeHi, longitudeHi, codeLength):
        self.latitudeLo, self.longitudeLo = latitudeLo, longitudeLo
        self.latitudeHi, self.longitudeHi = latitudeHi, longitudeHi
        self.codeLength = codeLength
        self.latitudeCenter = min(latitudeLo + (latitudeHi - latitudeLo) / 2, 90)
        self.longitudeCenter = min(longitudeLo + (longitudeHi - longitudeLo) / 2, 180)

    def __repr__(self):
        return str([self.latitudeLo, self.longitudeLo, self.latitudeHi, self.longitudeHi, self.latitudeCenter,
                    self.longitudeCenter, self.codeLength])

    def latlng(self):
        return [self.latitudeCenter, self.longitudeCenter]


def _data(code):
    return code.encode("utf-8", "surrogatepass")


def isValid(code):
    data = _data(code)
    return _kind(data, len(data)) > 0


def isShort(code):
    data = _data(code)
    return _kind(data, len(data)) == 3


def isFull(code):
    data = _data(code)
    return _kind(data, len(data)) == 5


def encode(latitude, longitude, codeLength=10):
    out = _text()
    n = _encode(latitude, longitude, codeLength, out, 32)
    if n < 0:
        mor_ffi.refuse("openlocationcode_encode", n)
    return out.raw[:n].decode("ascii")


def decode(code):
    data, out = _data(code), _f64x6()
    n = _decode(data, len(data), out, 6)
    if n < 0:
        raise ValueError(f"Passed Open Location Code is not a valid full code - {code}")
    area = CodeArea.__new__(CodeArea)
    (area.latitudeLo, area.longitudeLo, area.latitudeHi, area.longitudeHi, area.latitudeCenter,
     area.longitudeCenter) = out
    area.codeLength = n
    return area


def _with_place(f, code, latitude, longitude):
    data = _data(code)
    cap = len(data) + 32
    out = (ctypes.c_char * cap)()
    n = f(data, len(data), latitude, longitude, out, cap)
    if n < 0:
        mor_ffi.refuse(f"the code {code!r}", n)
    return out.raw[:n].decode("ascii")


def recoverNearest(code, referenceLatitude, referenceLongitude):
    return _with_place(_recover, code, referenceLatitude, referenceLongitude)


def shorten(code, latitude, longitude):
    return _with_place(_shorten, code, latitude, longitude)
