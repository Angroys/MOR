"""chemparse in Blood: `parse_formula`, which turns a chemical formula into a dictionary of amounts."""
import struct

import mor_ffi

_lib = mor_ffi.Library("chemparse")
_parse = _lib.bytes_out("chemparse_parse", "[u8]")


def parse_formula(text):
    text = str(text)
    if not text.isascii() and any(c.isdecimal() and c > "\x7f" for c in text):
        raise mor_ffi.Unsupported("digits of other scripts are not covered")
    out = _parse(text.encode("utf-8", "replace"))
    n = int.from_bytes(out[:8], "little")
    if not n:
        return {}
    return dict(zip(out[8 + 8 * n:].decode("ascii").split(" "), struct.unpack_from(f"<{n}d", out, 8)))
