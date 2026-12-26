"""natsort in Blood: `natsorted` and `index_natsorted` for lists of text."""
import array
import enum
import unicodedata

import mor_ffi

_lib = mor_ffi.Library("natsort")
_order = _lib.scalar("natsort_order", "[u8] u32 u32 mut[u32]")


class ns(enum.IntEnum):
    DEFAULT = 0
    INT = I = 0
    UNSIGNED = U = 0
    IGNORECASE = IC = 64


def index_natsorted(seq, key=None, reverse=False, alg=ns.DEFAULT):
    if alg not in (ns.DEFAULT, ns.IGNORECASE):
        raise mor_ffi.Unsupported("only the default and IGNORECASE are covered")
    keys = [key(x) for x in seq] if key else list(seq)
    if not keys:
        return []
    if set(map(type, keys)) != {str}:
        raise mor_ffi.Unsupported("only text is covered")
    text = "\n".join(keys)
    if not text.isascii():
        if any(c.isnumeric() and not c.isascii() for c in set(text)):
            raise mor_ffi.Unsupported("only the digits 0 to 9 are covered")
        text = unicodedata.normalize("NFD", text)
        if alg:
            text = text.casefold()
    if text.count("\n") != len(keys) - 1:
        raise mor_ffi.Unsupported("line breaks are not covered")
    if max(map(len, keys)) > 4300:
        raise mor_ffi.Unsupported("texts of more than 4,300 characters are not covered")
    data = text.encode("utf-8", "surrogatepass")
    out = array.array("I", bytes(4 * len(keys)))
    _order(data, len(data), bool(alg), bool(reverse), *mor_ffi.view(out))
    return out.tolist()


def natsorted(seq, key=None, reverse=False, alg=ns.DEFAULT):
    seq = list(seq)
    return [seq[i] for i in index_natsorted(seq, key, reverse, alg)]
