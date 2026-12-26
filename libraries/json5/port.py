"""json5 in Blood: `loads` and `load`. Blood turns JSON5 into JSON, and Python's `json` makes the objects."""
import json

import mor_ffi

_lib = mor_ffi.Library("json5")
_to_json = _lib.bytes_out("json5_to_json", "[u8] bool", lambda n: n + n // 4 + 64)


def _unique(pairs):
    result = dict(pairs)
    if len(result) < len(pairs):
        raise ValueError("Duplicate key found in object")
    return result


def loads(s, *, encoding=None, strict=True, allow_duplicate_keys=True, **options):
    if any(value is not None for value in options.values()):
        raise mor_ffi.Unsupported(f"the options {', '.join(options)}")
    if isinstance(s, bytes):
        s = s.decode(encoding or "utf-8")
    if not s:
        raise ValueError("Empty strings are not legal JSON5")
    try:
        data = s.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None
    return json.loads(_to_json(data, bool(strict)), object_pairs_hook=None if allow_duplicate_keys else _unique)


def load(fp, **options):
    return loads(fp.read(), **options)
