"""shortuuid in Blood: `encode` and `decode` with any ASCII alphabet. Random numbers and UUIDs come from Python."""
import math
import secrets
import uuid as _uu

import mor_ffi

_lib = mor_ffi.Library("shortuuid")
_encode = _lib.bytes_out("shortuuid_encode", "[u8] [u8] i64", lambda n: 136)
_decode = _lib.bytes_out("shortuuid_decode", "[u8] [u8]", lambda n: 16)


class ShortUUID:
    def __init__(self, alphabet=None):
        if alphabet is None:
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        self.set_alphabet(alphabet)

    def encode(self, uuid, pad_length=None):
        if not isinstance(uuid, _uu.UUID):
            raise ValueError("Input `uuid` must be a UUID object.")
        if pad_length is None:
            pad_length = self._length
        return _encode(uuid.bytes, self._chars, self._alpha_len, pad_length).decode("ascii")

    def decode(self, string, legacy=False):
        if not isinstance(string, str):
            raise ValueError("Input `string` must be a str.")
        if legacy:
            string = string[::-1]
        return _uu.UUID(bytes=_decode(string.encode("utf-8"), self._chars, self._alpha_len))

    def uuid(self, name=None, pad_length=None):
        if name is None:
            u = _uu.uuid4()
        elif name.lower().startswith(("http://", "https://")):
            u = _uu.uuid5(_uu.NAMESPACE_URL, name)
        else:
            u = _uu.uuid5(_uu.NAMESPACE_DNS, name)
        return self.encode(u, pad_length)

    def random(self, length=None):
        if length is None:
            length = self._length
        return "".join(secrets.choice(self._alphabet) for _ in range(length))

    def get_alphabet(self):
        return "".join(self._alphabet)

    def set_alphabet(self, alphabet):
        new = sorted(set(alphabet))
        if len(new) <= 1:
            raise ValueError("Alphabet with more than one unique symbols required.")
        try:
            chars = "".join(new).encode("ascii")
        except UnicodeEncodeError:
            raise mor_ffi.Unsupported("the alphabet must be ASCII") from None
        self._alphabet = new
        self._chars = chars
        self._alpha_len = len(new)
        self._length = int(math.ceil(math.log(2**128, self._alpha_len)))

    def encoded_length(self, num_bytes=16):
        return int(math.ceil(math.log(256) / math.log(self._alpha_len) * num_bytes))


_global_instance = ShortUUID()
encode = _global_instance.encode
decode = _global_instance.decode
uuid = _global_instance.uuid
random = _global_instance.random
get_alphabet = _global_instance.get_alphabet
set_alphabet = _global_instance.set_alphabet
