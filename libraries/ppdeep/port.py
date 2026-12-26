"""ppdeep in Blood: `hash`, `hash_from_file` and `compare`."""
import os

import mor_ffi

_lib = mor_ffi.Library("ppdeep")
_hash = _lib.bytes_out("ppdeep_hash", "[u8]", lambda n: 160)
_compare = _lib.scalar("ppdeep_compare", "u64 [u8] [u8] u64 [u8] [u8]", "u64")


def hash(buf):
    if isinstance(buf, str):
        buf = buf.encode()
    elif not isinstance(buf, bytes):
        raise TypeError("Argument must be of bytes or string type, not %r" % type(buf))
    return _hash(buf).decode("ascii")


def hash_from_file(filename):
    if not isinstance(filename, str):
        raise TypeError("Argument must be of string type, not %r" % type(filename))
    if not os.path.isfile(filename):
        raise IOError("File not found")
    if not os.access(filename, os.R_OK):
        raise IOError("File is not readable")
    with open(filename, "rb") as f:
        return hash(f.read())


def compare(hash1, hash2):
    if not (isinstance(hash1, str) and isinstance(hash2, str)):
        raise TypeError("Arguments must be of string type")
    try:
        size1, a1, a2 = hash1.split(":")
        size2, b1, b2 = hash2.split(":")
        size1, size2 = int(size1), int(size2)
    except ValueError:
        raise ValueError("Invalid hash format") from None
    if not (0 <= size1 < 1 << 40 and 0 <= size2 < 1 << 40):
        raise mor_ffi.Unsupported("a block size below 0 or above 2**40")
    try:
        a1, a2, b1, b2 = a1.encode("ascii"), a2.encode("ascii"), b1.encode("ascii"), b2.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("hashes must be ASCII") from None
    return _compare(size1, a1, len(a1), a2, len(a2), size2, b1, len(b1), b2, len(b2))
