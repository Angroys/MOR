"""logfmt in Blood: `parse` and `format`. Lists and dictionaries cross in one piece, in Python's marshal format."""
import itertools
import marshal
import numbers

import mor_ffi

_lib = mor_ffi.Library("logfmt")
_parse = _lib.bytes_out("logfmt_parse", "[u8]", lambda n: n * 2 + 64)
_format = _lib.bytes_out("logfmt_format", "[u8] bool", lambda n: n * 2 + 64)
_BLOCK = 512


def _pack(items):
    try:
        return marshal.dumps(items, 2)
    except ValueError:
        raise mor_ffi.Unsupported("only plain Python types are covered") from None


def parse(stream):
    if type(stream) is list:
        yield from marshal.loads(_parse(_pack(stream)))
        return
    lines = iter(stream)
    while block := list(itertools.islice(lines, _BLOCK)):
        yield from marshal.loads(_parse(_pack(block)))


def _simple(value):
    """What Blood does not print itself, printed by Python: bytes for a number, text for anything else."""
    if value is None or type(value) in (bool, float, str) or type(value) is int and abs(value) < 1 << 31:
        return value
    return str(value).encode() if isinstance(value, numbers.Number) else str(value)


def format(*args):
    try:
        data = _format(marshal.dumps(args, 2), False)
    except (mor_ffi.Unsupported, ValueError):
        dicts = [{"%s" % k: _simple(v) for k, v in d.items()} for d in args]
        if any(len(d) < len(old) for d, old in zip(dicts, args)):
            raise mor_ffi.Unsupported("keys that look the same") from None
        data = _format(_pack(dicts), True)
    yield from marshal.loads(data)
