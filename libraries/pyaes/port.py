"""pyaes in Blood: AES in the modes ECB, CBC, CFB, OFB and CTR."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("pyaes")
_expand = _lib.bytes_out("pyaes_expand", "[u8]", lambda n: 480)
_block = _lib.bytes_out("pyaes_block", "[u8] [u32] bool bool mut[u8]", lambda n: 16)
# The buffer is always long enough, so a call never runs twice and the state moves on once.
_feedback = _lib.bytes_out("pyaes_feedback", "[u8] [u32] bool u64 mut[u8]", lambda n: n)
_stream = _lib.bytes_out("pyaes_stream", "[u8] [u32] mut[u8] mut[u8]", lambda n: n)
_increment = _lib.function("pyaes_increment", "mut[u8]", None)
_Block = ctypes.c_uint8 * 16
_State = ctypes.c_uint8 * 17


def _data(text):
    """bytes. A str stands for one byte per character, as in pyaes."""
    if type(text) is bytes:
        return text
    if isinstance(text, str):
        try:
            return text.encode("latin-1")
        except UnicodeEncodeError:
            raise mor_ffi.Unsupported("characters above U+00FF") from None
    if isinstance(text, (bytearray, memoryview)) and len(text):
        raise TypeError("data must be bytes or str")
    raise mor_ffi.Unsupported("data must be bytes or str")


def _keys(key):
    if len(key) not in (16, 24, 32):
        raise ValueError("Invalid key size")
    if not isinstance(key, (bytes, bytearray)):
        raise TypeError("a bytes-like object is required for the key")
    return _expand(bytes(key))


def _iv(iv):
    if iv is None:
        return bytes(16)
    if len(iv) != 16:
        raise ValueError("initialization vector must be 16 bytes")
    return _data(iv)


class AES:
    def __init__(self, key):
        self._k = _keys(key)

    def _run(self, block, forward):
        if len(block) != 16:
            raise ValueError("wrong block length")
        try:
            block = bytes(block)
        except ValueError:
            raise mor_ffi.Unsupported("values outside 0 to 255") from None
        return list(_block(block, self._k, len(self._k) // 4, forward, False, _Block(), 16))

    def encrypt(self, plaintext):
        return self._run(plaintext, True)

    def decrypt(self, ciphertext):
        return self._run(ciphertext, False)


class Counter:
    def __init__(self, initial_value=1):
        self._counter = _Block(*(initial_value & (1 << 128) - 1).to_bytes(16, "big"))

    @property
    def value(self):
        return list(self._counter)

    def increment(self):
        _increment(self._counter, 16)


class AESModeOfOperationECB:
    name = "Electronic Codebook (ECB)"
    _cbc = False

    def __init__(self, key):
        self._k = _keys(key)
        self._n = len(self._k) // 4
        self._chain = _Block()

    def encrypt(self, plaintext):
        if len(plaintext) != 16:
            raise ValueError("plaintext block must be 16 bytes")
        return _block(_data(plaintext), self._k, self._n, True, self._cbc, self._chain, 16)

    def decrypt(self, ciphertext):
        if len(ciphertext) != 16:
            raise ValueError("ciphertext block must be 16 bytes")
        return _block(_data(ciphertext), self._k, self._n, False, self._cbc, self._chain, 16)


class AESModeOfOperationCBC(AESModeOfOperationECB):
    name = "Cipher-Block Chaining (CBC)"
    _cbc = True

    def __init__(self, key, iv=None):
        chain = _Block(*_iv(iv))
        super().__init__(key)
        self._chain = chain


class AESModeOfOperationCFB:
    name = "Cipher Feedback (CFB)"

    def __init__(self, key, iv, segment_size=1):
        if segment_size < 0:
            raise mor_ffi.Unsupported("a negative segment size")
        self._shift = _Block(*_iv(iv))
        # pyaes on Python 3 stops at the first segment if the vector is not bytes.
        self._broken = not isinstance(iv, bytes)
        self._segment_bytes = segment_size or 1
        self._k = _keys(key)

    @property
    def segment_bytes(self):
        return self._segment_bytes

    def _run(self, text, forward):
        if len(text) % self._segment_bytes != 0:
            raise ValueError("the block must be a multiple of segment_size")
        data = _data(text)
        if self._broken and data:
            raise TypeError("the initialization vector must be bytes")
        return _feedback(data, self._k, len(self._k) // 4, forward, self._segment_bytes, self._shift, 16)

    def encrypt(self, plaintext):
        return self._run(plaintext, True)

    def decrypt(self, ciphertext):
        if self._segment_bytes > 16:
            raise mor_ffi.Unsupported("decryption with segments above 16 bytes, which fails in pyaes")
        return self._run(ciphertext, False)


class AESModeOfOperationOFB:
    name = "Output Feedback (OFB)"

    def __init__(self, key, iv=None):
        self._state = _State(*_iv(iv), 16)
        self._k = _keys(key)

    def encrypt(self, plaintext):
        return _stream(_data(plaintext), self._k, len(self._k) // 4, None, 0, self._state, 17)

    decrypt = encrypt


class AESModeOfOperationCTR:
    name = "Counter (CTR)"

    def __init__(self, key, counter=None):
        self._k = _keys(key)
        if counter is None:
            counter = Counter()
        elif type(counter) is not Counter:
            raise mor_ffi.Unsupported("only the Counter of this port, without own changes")
        self._counter = counter
        self._state = _State(*bytes(16), 16)

    def encrypt(self, plaintext):
        return _stream(_data(plaintext), self._k, len(self._k) // 4, self._counter._counter, 16, self._state, 17)

    decrypt = encrypt


AESModesOfOperation = {"ctr": AESModeOfOperationCTR, "cbc": AESModeOfOperationCBC, "cfb": AESModeOfOperationCFB,
                       "ecb": AESModeOfOperationECB, "ofb": AESModeOfOperationOFB}
