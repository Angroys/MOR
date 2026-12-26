"""word2number in Blood: `w2n.word_to_num`, here `word_to_num`."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("word2number")
_convert = _lib.scalar("word2number_convert", "[u8] mut[f64]")
_Out = ctypes.c_double * 1


def word_to_num(number_sentence):
    if type(number_sentence) is not str:
        raise ValueError("Type of input is not string! Please enter a valid number word")
    try:
        data = number_sentence.encode("ascii")
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("only ASCII text is covered") from None
    out = _Out()
    kind = _convert(data, len(data), out, 1)
    if kind == 1:
        return int(out[0])
    if kind == 2:
        return out[0]
    if kind == 3:
        return int(number_sentence)
    raise ValueError("Not a valid number. Please enter a valid number word (eg. two million twenty three thousand)")
