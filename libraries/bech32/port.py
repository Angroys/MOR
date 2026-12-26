"""bech32 in Blood: Bech32 text and segwit addresses."""
import mor_ffi

_lib = mor_ffi.Library("bech32")
_encode = _lib.bytes_out("bech32_encode", "[u8] [u8]")
_decode = _lib.bytes_out("bech32_decode", "[u8]")
_convert = _lib.bytes_out("bech32_convertbits", "[u8] u64 u64 bool", lambda n: n * 8 + 8)
_segwit_decode = _lib.bytes_out("bech32_segwit_decode", "[u8] [u8]")
_segwit_encode = _lib.bytes_out("bech32_segwit_encode", "[u8] [u8] u8", lambda n: n * 2 + 128)
_SEQUENCES = (list, tuple, bytes, bytearray, range)


def _prefix(hrp):
    if not isinstance(hrp, str):
        raise mor_ffi.Unsupported("the prefix must be a str")
    try:
        return hrp.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("the prefix must be ASCII") from None


def _values(data):
    """bytes, or None if a value is above 255 or negative."""
    if not isinstance(data, _SEQUENCES):
        raise mor_ffi.Unsupported("the values must be a list, tuple, range or bytes")
    try:
        return bytes(data)
    except ValueError:
        return None


def bech32_encode(hrp, data):
    values = _values(data)
    if values is None:
        if min(data) < 0:
            raise mor_ffi.Unsupported("negative values")
        raise IndexError("a value is above 31")
    try:
        return _encode(_prefix(hrp), values, len(values)).decode("ascii")
    except ValueError:
        raise IndexError("a value is above 31") from None


def bech32_decode(bech):
    try:
        r = _decode(bech.encode("utf-8", "surrogatepass"))
    except ValueError:
        return None, None
    n = r[0] + 1
    return r[1:n].decode("ascii"), list(r[n:])


def convertbits(data, frombits, tobits, pad=True):
    if not (1 <= frombits <= 8 and 1 <= tobits <= 8):
        raise mor_ffi.Unsupported("groups must have 1 to 8 bits")
    values = _values(data)
    if values is None:
        return None
    try:
        return list(_convert(values, frombits, tobits, bool(pad)))
    except ValueError:
        return None


def decode(hrp, addr):
    hrp = _prefix(hrp)
    try:
        r = _segwit_decode(addr.encode("utf-8", "surrogatepass"), hrp, len(hrp))
    except ValueError:
        return None, None
    return r[0], list(r[1:])


def encode(hrp, witver, witprog):
    hrp = _prefix(hrp)
    program = _values(witprog)
    if program is None:
        return None
    if witver < 0:
        raise mor_ffi.Unsupported("negative version")
    if witver > 31:
        raise IndexError("the version is above 31")
    try:
        return _segwit_encode(program, hrp, len(hrp), witver).decode("ascii")
    except ValueError:
        return None
