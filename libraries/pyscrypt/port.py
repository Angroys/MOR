"""pyscrypt in Blood: `hash`."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("pyscrypt")
_hash = _lib.function("pyscrypt_hash", "[u8] [u8] u64 u64 u64 u64 mut[u8]")


def hash(password, salt, N, r, p, dkLen):
    if not isinstance(password, bytes):
        raise ValueError("password must be a byte array")
    if not isinstance(salt, bytes):
        raise ValueError("salt must be a byte array")
    if N < 2 or (N & (N - 1)):
        raise ValueError("Scrypt N must be a power of 2 greater than 1")
    if r < 0 or p < 0:
        raise mor_ffi.Unsupported("negative r or p")
    if N * r * 128 > 1 << 31 or r * p >= 1 << 24:
        raise mor_ffi.Unsupported("more than 2 GB of memory")
    if r == 0 and p > 0:
        raise ValueError("r must be positive")
    size = max(dkLen, 0)
    out = bytearray(size)
    n = _hash(password, len(password), salt, len(salt), N, r, p, size, (ctypes.c_char * size).from_buffer(out), size)
    if n < 0:
        mor_ffi.refuse("pyscrypt_hash", n)
    if n == 0:
        _lib.check()
    return bytes(out)
