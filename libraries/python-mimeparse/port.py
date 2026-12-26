"""python-mimeparse in Blood: `best_match`, `quality` and the functions that they are made of."""
import array
import marshal

import mor_ffi

_lib = mor_ffi.Library("python-mimeparse")
_parse = _lib.bytes_out("mimeparse_parse", "[u8] bool", lambda n: n * 3 + 64)
_best_match = _lib.bytes_out("mimeparse_best_match", "[u8]")
_quality = _lib.scalar("mimeparse_quality", "[u8] [u8] mut[f64]")
_quality_parsed = _lib.scalar("mimeparse_quality_parsed", "[u8] mut[f64]")


class MimeTypeParseException(ValueError):
    pass


def _encode(text):
    if not isinstance(text, str):
        raise TypeError("a media type must be text")
    try:
        return text.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None


def _pack(value):
    try:
        return marshal.dumps(value, 2)
    except ValueError:
        raise mor_ffi.Unsupported("only plain Python types are covered") from None


def _call(f, *args):
    try:
        return f(*args)
    except mor_ffi.Unsupported:
        raise
    except ValueError:
        raise MimeTypeParseException("a media type cannot be parsed") from None


def parse_mime_type(mime_type):
    return marshal.loads(_call(_parse, _encode(mime_type), False))


def parse_media_range(range):
    return marshal.loads(_call(_parse, _encode(range), True))


def _pair(f, *args):
    result = array.array("d", (0, 0))
    code = f(*args, *mor_ffi.view(result))
    if code < 0:
        if code == -1:
            raise MimeTypeParseException("a media type cannot be parsed")
        mor_ffi.refuse("mimeparse_quality", code)
    q, fitness = result
    return q, fitness if fitness >= 0 else -1


def quality_and_fitness_parsed(mime_type, parsed_ranges):
    data = _pack((mime_type, list(parsed_ranges)))
    return _pair(_quality_parsed, data, len(data))


def quality_parsed(mime_type, parsed_ranges):
    return quality_and_fitness_parsed(mime_type, parsed_ranges)[0]


def quality(mime_type, ranges):
    mime, data = _encode(mime_type), _encode(ranges)
    return _pair(_quality, mime, len(mime), data, len(data))[0]


def best_match(supported, header):
    return _call(_best_match, _pack((header, list(supported))))[1:].decode()
