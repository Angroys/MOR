"""num2words in Blood: `num2words` for English cardinals, ordinals and years."""
from decimal import Decimal

import mor_ffi

_lib = mor_ffi.Library("num2words")
_size = lambda n: 4 * n + 200
_whole = _lib.bytes_out("num2words_whole", "[u8] u32 u32", _size)
_float = _lib.bytes_out("num2words_float", "[u8] f64 u64", _size)
_MODES = {"cardinal": 0, "ordinal": 1, "ordinal_num": 2, "year": 3}


def num2words(number, ordinal=False, lang="en", to="cardinal", **kwargs):
    if lang != "en" or kwargs:
        raise mor_ffi.Unsupported("only English without extra options is covered")
    if ordinal:
        to = "ordinal"
    if to not in _MODES:
        if to == "currency":
            raise mor_ffi.Unsupported("currency is not covered")
        raise NotImplementedError()
    if isinstance(number, str):
        try:
            number = int(number) if number.isascii() and number.lstrip("+-").isdigit() else None
        except ValueError:
            number = None
        if number is None:
            raise mor_ffi.Unsupported("text is covered only if it is a whole number")
        if to == "year" and number < 0 or to == "ordinal_num":
            raise mor_ffi.Unsupported("the original goes through Decimal here")
    if type(number) is float:
        if not -2.0**53 < number < 2.0**53:
            raise mor_ffi.Unsupported("floats are covered up to 2**53")
        if number != int(number):
            if to != "cardinal":
                if to == "year":
                    raise mor_ffi.Unsupported("a year must be whole")
                raise TypeError(f"Cannot treat float {number} as ordinal.")
            precision = -Decimal(repr(number)).as_tuple().exponent
            if precision > 17:
                raise mor_ffi.Unsupported("more than 17 decimal places are not covered")
            return _float(str(abs(int(number))).encode(), number, precision).decode()
        if to in ("year", "ordinal_num"):
            raise mor_ffi.Unsupported("a year or ordinal number must be an int")
        number = int(number)
    if type(number) is not int:
        raise mor_ffi.Unsupported("only int, float and text are covered")
    if number < 0 and to in ("ordinal", "ordinal_num"):
        raise TypeError(f"Cannot treat negative num {number} as ordinal.")
    if abs(number) >= 10**306:
        raise OverflowError("the number is too large")
    return _whole(str(abs(number)).encode(), number < 0, _MODES[to]).decode()
