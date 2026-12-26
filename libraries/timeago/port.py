"""timeago in Blood: `format`."""
import datetime

import mor_ffi

_lib = mor_ffi.Library("timeago")
_delta = _lib.function("timeago_delta", "i64 i64 i64 u64 mut[u8]")
_texts = _lib.bytes_out("timeago_texts", "[u8] [u8] u64")
_read = _lib.scalar("timeago_read", "[u8] mut[i64]")
_EPOCH = datetime.datetime(1970, 1, 1)
_LOCALES = {name: i for i, name in enumerate(
    "bg ca da de el en en_short es eu fa_IR fi fr gl guj_IN he hu in_BG in_HI in_ID is it ja ko ml my nb_NO nl nn_NO pt_BR pt_PT "
    "ro sv_SE ta th tr vi zh_CN zh_TW ar lt pl ru sk uk".split())}
_ENGLISH = _LOCALES["en"]


class ParameterUnvalid(Exception):
    pass


def _bytes(text):
    return text.encode("utf-8", "surrogatepass")


def _time(value, name):
    if isinstance(value, datetime.datetime):
        return value
    if isinstance(value, datetime.date):
        return datetime.datetime(value.year, value.month, value.day)
    if isinstance(value, datetime.time):
        raise mor_ffi.Unsupported("a time without a date is not covered")
    if isinstance(value, (int, float)):
        return datetime.datetime.fromtimestamp(value)
    if isinstance(value, str):
        data, out = _bytes(value), mor_ffi.ctypes.c_int64()
        code = _read(data, len(data), mor_ffi.ctypes.byref(out), 1)
        if code == 1:
            return _EPOCH + datetime.timedelta(0, out.value)
        if code == -2:
            raise mor_ffi.Unsupported("this form of time is not covered")
    raise ParameterUnvalid(f"the parameter `{name}` is not a time")


def format(date, now=None, locale="en"):
    locale = _LOCALES.get(locale, _ENGLISH) if isinstance(locale, str) else _ENGLISH
    if not isinstance(date, datetime.timedelta):
        if isinstance(date, str) and isinstance(now, str):
            data = _bytes(now)
            try:
                return _texts(_bytes(date), data, len(data), locale).decode()
            except ValueError:
                raise ParameterUnvalid("the parameters should be times") from None
        if now is None:
            now = datetime.datetime.now()
        date = _time(now, "now") - _time(date, "date")
    out = (mor_ffi.ctypes.c_char * 256)()
    n = _delta(date.days, date.seconds, date.microseconds, locale, out, 256)
    if not n:
        _lib.check()
    return out[:n].decode()
