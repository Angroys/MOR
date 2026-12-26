"""titlecase in Blood: `titlecase`."""
import mor_ffi

_lib = mor_ffi.Library("titlecase")
_run = _lib.bytes_out("titlecase_run", "[u8] u32 u32", lambda n: n + 16)


def titlecase(text, callback=None, small_first_last=True, preserve_blank_lines=False):
    if callback is not None:
        raise mor_ffi.Unsupported("a callback is not covered")
    if isinstance(text, bytes):
        raise TypeError("text must be str")
    try:
        data = text.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None
    return _run(data, bool(small_first_last), bool(preserve_blank_lines)).decode()
