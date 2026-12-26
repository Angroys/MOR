"""pyDes in Blood: `des` and `triple_des`. The classes follow pyDes, and the encryption runs in Blood."""
import mor_ffi

_lib = mor_ffi.Library("pyDes")
_schedule = _lib.bytes_out("pydes_schedule", "[u8]", lambda n: n * 16)
_run = _lib.bytes_out("pydes_run", "[u8] [u8] [u8] bool", lambda n: n)

ECB = 0
CBC = 1
PAD_NORMAL = 1
PAD_PKCS5 = 2


def _bytes(data):
    if type(data) is bytes or data is None:
        return data
    if isinstance(data, str):
        try:
            return data.encode("ascii")
        except UnicodeEncodeError:
            raise ValueError("pyDes can only work with encoded strings, not Unicode.") from None
    raise mor_ffi.Unsupported("only bytes and ASCII str")


def _pad_byte(pad):
    pad = _bytes(pad)
    if pad and len(pad) != 1:
        raise mor_ffi.Unsupported("a pad of more than one byte")
    return pad


class _Cipher:
    block_size = 8

    def __init__(self, mode, IV, pad, padmode):
        if IV:
            IV = _bytes(IV)
        if pad:
            pad = _pad_byte(pad)
        if pad and padmode == PAD_PKCS5:
            raise ValueError("Cannot use a pad character with PAD_PKCS5")
        if IV and len(IV) != 8:
            raise ValueError("Invalid Initial Value (IV), must be a multiple of 8 bytes")
        self._mode = mode
        self._iv = IV
        self._padding = pad
        self._padmode = padmode

    def getKey(self):
        return self._key

    def getMode(self):
        return self._mode

    def setMode(self, mode):
        self._mode = mode

    def getPadding(self):
        return self._padding

    def setPadding(self, pad):
        self._padding = _pad_byte(pad)

    def getPadMode(self):
        return self._padmode

    def setPadMode(self, mode):
        self._padmode = mode

    def getIV(self):
        return self._iv

    def setIV(self, IV):
        if not IV or len(IV) != 8:
            raise ValueError("Invalid Initial Value (IV), must be a multiple of 8 bytes")
        self._iv = _bytes(IV)

    def _pad_data(self, data, pad, padmode):
        if padmode is None:
            padmode = self._padmode
        if pad and padmode == PAD_PKCS5:
            raise ValueError("Cannot use a pad character with PAD_PKCS5")
        if padmode == PAD_NORMAL:
            if len(data) % 8 == 0:
                return data
            pad = pad or self._padding
            if not pad:
                raise ValueError("Data must be a multiple of 8 bytes in length. Use padmode=PAD_PKCS5 or set the pad "
                                 "character.")
            return data + (8 - len(data) % 8) * pad
        if padmode == PAD_PKCS5:
            n = 8 - len(data) % 8
            return data + bytes([n]) * n
        return data

    def _unpad_data(self, data, pad, padmode):
        if not data:
            return data
        if pad and padmode == PAD_PKCS5:
            raise ValueError("Cannot use a pad character with PAD_PKCS5")
        if padmode is None:
            padmode = self._padmode
        if padmode == PAD_NORMAL:
            pad = pad or self._padding
            if pad:
                data = data[:-8] + data[-8:].rstrip(pad)
        elif padmode == PAD_PKCS5:
            data = data[:-data[-1]]
        return data

    def _crypt(self, data, forward):
        if not data:
            # pyDes returns an empty str, except for Triple DES in CBC mode.
            return b"" if self._mode == CBC and len(self._keys) > 128 else ""
        if len(data) % 8 != 0:
            if not forward or not self._padding:
                raise ValueError("Invalid data length, data must be a multiple of 8 bytes.")
            data += (8 - len(data) % 8) * self._padding
        iv = b""
        if self._mode == CBC:
            iv = self._iv
            if not iv:
                raise ValueError("For CBC mode, you must supply the Initial Value (IV) for ciphering")
        return _run(data, self._keys, len(self._keys), iv, len(iv), forward)

    def encrypt(self, data, pad=None, padmode=None):
        data = _bytes(data)
        return self._crypt(self._pad_data(data, _pad_byte(pad), padmode), True)

    def decrypt(self, data, pad=None, padmode=None):
        data, pad = _bytes(data), _pad_byte(pad)
        return self._unpad_data(self._crypt(data, False), pad, padmode)


class des(_Cipher):
    ENCRYPT = 0
    DECRYPT = 1
    key_size = 8

    def __init__(self, key, mode=ECB, IV=None, pad=None, padmode=PAD_NORMAL):
        if len(key) != 8:
            raise ValueError("Invalid DES key size. Key must be exactly 8 bytes long.")
        super().__init__(mode, IV, pad, padmode)
        self.setKey(key)

    def setKey(self, key):
        key = _bytes(key)
        if len(key) != 8:
            raise mor_ffi.Unsupported("a key that is not 8 bytes long")
        self._key = key
        self._keys = _schedule(key)

    def crypt(self, data, crypt_type):
        return self._crypt(_bytes(data), crypt_type == des.ENCRYPT)


class triple_des(_Cipher):
    def __init__(self, key, mode=ECB, IV=None, pad=None, padmode=PAD_NORMAL):
        super().__init__(mode, IV, pad, padmode)
        self.setKey(key)

    def setKey(self, key):
        if len(key) not in (16, 24):
            raise ValueError("Invalid triple DES key size. Key must be either 16 or 24 bytes long")
        self.key_size = len(key)
        key = _bytes(key)
        if self._mode == CBC and not self._iv:
            self._iv = key[:8]
        self._key = key
        self._keys = _schedule(key if len(key) == 24 else key + key[:8])
