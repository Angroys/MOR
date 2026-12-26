"""luhn in Blood: `checksum`, `verify`, `generate` and `append`."""
import mor_ffi

_lib = mor_ffi.Library("luhn")
_checksum = _lib.scalar("luhn_checksum", "[u8]")
_generate = _lib.scalar("luhn_generate", "[u8]")


def _call(f, string):
    if not isinstance(string, str):
        raise mor_ffi.Unsupported("only text")
    if not string.isascii():
        raise mor_ffi.Unsupported("text outside ASCII")
    r = f(string.encode("ascii"), len(string))
    if r < 0:
        raise ValueError("the text must hold digits only")
    return r - 1


def checksum(string):
    return _call(_checksum, string)


def verify(string):
    return _call(_checksum, string) == 0


def generate(string):
    return _call(_generate, string)


def append(string):
    return string + str(_call(_generate, string))
