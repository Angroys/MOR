"""sqids in Blood: the `Sqids` class."""
import array

import mor_ffi

_lib = mor_ffi.Library("sqids")
_prepare = _lib.bytes_out("sqids_prepare", "[u8] [u8] bool", lambda n: 8192)
_encode = _lib.bytes_out("sqids_encode", "[u8] [u8] u64 [u64]", lambda n: 256)
_decode = _lib.bytes_out("sqids_decode", "[u8] [u8]", lambda n: n * 8 + 8)

DEFAULT_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
DEFAULT_MIN_LENGTH = 0
#: The default list is in the Blood code. Leave out `blocklist` to use it.
DEFAULT_BLOCKLIST = object()


class Sqids:
    def __init__(self, alphabet=DEFAULT_ALPHABET, min_length=DEFAULT_MIN_LENGTH, blocklist=DEFAULT_BLOCKLIST):
        if not alphabet.isascii():
            raise ValueError("Alphabet cannot contain multibyte characters")
        if len(alphabet) < 3:
            raise ValueError("Alphabet length must be at least 3")
        if len(set(alphabet)) != len(alphabet):
            raise ValueError("Alphabet must contain unique characters")
        if not isinstance(min_length, int) or isinstance(min_length, bool):
            raise TypeError("Minimum length must be an int")
        if min_length < 0 or min_length > 255:
            raise ValueError("Minimum length has to be between 0 and 255")
        chars = alphabet.encode("ascii")
        defaults = blocklist is DEFAULT_BLOCKLIST
        words = b""
        if not defaults:
            blocklist = list(blocklist)
            if any(len(w) > 65535 for w in blocklist):
                raise mor_ffi.Unsupported("a blocked word above 65,535 characters")
            # A word with other characters can never match an ASCII alphabet.
            words = b"".join(w.lower().encode("ascii") + b"\xff" for w in blocklist
                             if len(w) >= 3 and w.lower().isascii())
        r = _prepare(chars, words, len(words), defaults)
        self._alphabet, self._blocked = r[:len(chars)], r[len(chars):]
        self._min_length = min_length

    def encode(self, numbers):
        if not numbers:
            return ""
        try:
            a = array.array("Q", numbers)
        except OverflowError:
            raise ValueError("Encoding supports numbers between 0 and 9223372036854775807") from None
        return _encode(self._alphabet, self._blocked, len(self._blocked), self._min_length,
                       *a.buffer_info()).decode("ascii")

    def decode(self, id_):
        if not id_ or not id_.isascii():
            return []
        r = array.array("Q")
        r.frombytes(_decode(id_.encode("ascii"), self._alphabet, len(self._alphabet)))
        return r.tolist()
