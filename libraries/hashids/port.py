"""hashids in Blood: the `Hashids` class."""
import array

import mor_ffi

_lib = mor_ffi.Library("hashids")
_prepare = _lib.bytes_out("hashids_prepare", "[u8] [u32]", lambda n: n + 16)
_encode = _lib.bytes_out("hashids_encode", "[u8] [u8] [u8] [u32] u64 [u64]", lambda n: 256)
_decode = _lib.bytes_out("hashids_decode", "[u8] [u8] [u8] [u8] [u32] u64", lambda n: n * 8 + 8)


class Hashids:
    ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890"

    def __init__(self, salt="", min_length=0, alphabet=ALPHABET):
        self._min_length = max(int(min_length), 0)
        try:
            chars = alphabet.encode("ascii")
        except UnicodeEncodeError:
            raise mor_ffi.Unsupported("the alphabet must be ASCII") from None
        self._salt = salt.encode("utf-32-le", "surrogatepass")
        r = _prepare(chars, self._salt, len(salt))
        a, s = r[0] + 2, r[0] + 2 + r[1]
        self._alphabet, self._separators, self._guards = r[2:a], r[a:s], r[s:]
        self._setup = (self._separators, len(self._separators), self._guards, len(self._guards), self._salt, len(salt),
                       self._min_length)

    def encode(self, *values):
        if not values:
            return ""
        try:
            numbers = array.array("Q", values)
        except (TypeError, OverflowError):
            return self._other(values)
        return _encode(self._alphabet, *self._setup, *numbers.buffer_info()).decode("ascii")

    def _other(self, values):
        """Values that are not all int from 0 to 2**64 - 1."""
        for x in values:
            try:
                if not (x == int(x) and x >= 0):
                    return ""
            except ValueError:
                return ""
        if all(isinstance(x, int) for x in values):
            raise mor_ffi.Unsupported("numbers above 64 bits")
        raise TypeError("only whole numbers of type int")

    def decode(self, hashid):
        if not hashid or not isinstance(hashid, str):
            return ()
        try:
            data = hashid.encode("ascii")
        except UnicodeEncodeError:
            return ()
        r = array.array("Q")
        r.frombytes(_decode(data, self._alphabet, len(self._alphabet), *self._setup))
        return tuple(r)

    def encode_hex(self, hex_str):
        try:
            return self.encode(*(int("1" + hex_str[i:i + 12], 16) for i in range(0, len(hex_str), 12)))
        except ValueError:
            return ""

    def decode_hex(self, hashid):
        return "".join(("%x" % x)[1:] for x in self.decode(hashid))
