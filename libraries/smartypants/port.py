"""smartypants in Blood: `smartypants`, `Attr` and the `convert_` functions."""
import mor_ffi

_lib = mor_ffi.Library("smartypants")
_run = _lib.bytes_out("smartypants_run", "[u8] u32")
_convert = _lib.bytes_out("smartypants_convert", "[u8] u32")


class _Attr:
    q = 1 << 0
    b = 1 << 1
    B = 1 << 2 | b
    mask_b = b | B
    d = 1 << 3
    D = 1 << 4 | d
    i = 1 << 5 | d
    mask_d = d | D | i
    e = 1 << 6
    w = 1 << 7
    u = 1 << 8
    h = 1 << 9
    s = 1 << 9 | 1 << 8
    mask_o = u | h | s
    set0 = 0
    set1 = q | b | d | e
    set2 = q | b | D | e
    set3 = q | b | i | e
    default = set1


Attr = _Attr()


def smartypants(text, attr=None):
    if attr is None:
        attr = Attr.default
    return _run(text.encode("utf-8", "surrogatepass"), attr & 1023).decode("utf-8", "surrogatepass")


def _converter(what):
    def convert(text):
        return _convert(text.encode("utf-8", "surrogatepass"), what).decode("utf-8", "surrogatepass")
    return convert


convert_quotes = _converter(0)
convert_backticks = _converter(1)
convert_single_backticks = _converter(2)
convert_dashes = _converter(3)
convert_dashes_oldschool = _converter(4)
convert_dashes_oldschool_inverted = _converter(5)
convert_ellipses = _converter(6)
process_escapes = _converter(7)
_entities = [_converter(8), _converter(9), _converter(10)]


def convert_entities(text, mode):
    if mode not in (0, 1, 2):
        raise ValueError("the mode is 0, 1 or 2")
    return _entities[mode](text)
