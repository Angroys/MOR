"""asciichartpy in Blood: `plot(series, cfg)` and the colour constants."""
import array
import re
from itertools import accumulate, chain
from math import isnan, nan

import mor_ffi

black, red, green, yellow = "\033[30m", "\033[31m", "\033[32m", "\033[33m"
blue, magenta, cyan, lightgray = "\033[34m", "\033[35m", "\033[36m", "\033[37m"
default, darkgray, lightred, lightgreen = "\033[39m", "\033[90m", "\033[91m", "\033[92m"
lightyellow, lightblue, lightmagenta, lightcyan = "\033[93m", "\033[94m", "\033[95m", "\033[96m"
white, reset = "\033[97m", "\033[0m"

_lib = mor_ffi.Library("asciichartpy")
_plot = _lib.function("asciichartpy_plot", "[f64] [u64] f64 f64 f64 u64 u64 u32 [u8] [u64] mut[u8]")
_SYMBOLS = ["┼", "┤", "╶", "╴", "─", "╰", "╭", "╮", "╯", "│"]
_FORMAT = re.compile(r"([^{}]*)\{:([1-9]\d{0,2})?\.(\d|1[0-8])f\}([^{}]*)", re.ASCII)


def plot(series, cfg=None):
    if len(series) == 0:
        return ""
    if not isinstance(series[0], list):
        if all(isnan(n) for n in series):
            return ""
        series = [series]
    cfg = cfg or {}
    data = array.array("d", chain.from_iterable(series))
    ends = array.array("Q", accumulate(map(len, series)))
    form = _FORMAT.fullmatch(cfg.get("format", "{:8.2f} "))
    offset, symbols, colors = cfg.get("offset", 3), cfg.get("symbols", _SYMBOLS), cfg.get("colors", [None])
    if not form or not isinstance(offset, int) or offset < 1 or len(symbols) < 10 or not colors:
        raise mor_ffi.Unsupported("this format, offset, number of symbols or list of colours is not covered")
    texts = [*symbols[:10], form[1], form[4], *(c or "" for c in colors)]
    everything = "".join(texts)
    if not (form[1] + form[4]).isascii() or any(c.isspace() and c > "\x7f" for c in everything):
        raise mor_ffi.Unsupported("the format must be ASCII, and special white space is not covered")
    limits = [float(cfg[k]) if k in cfg else nan for k in ("min", "max", "height")]
    if any(k in cfg and not abs(v) < 2**53 for k, v in zip(("min", "max", "height"), limits)):
        raise mor_ffi.Unsupported("min, max and height must be numbers below 2 ** 53")
    parts = [t.encode() for t in texts]
    text, text_ends = b"".join(parts), array.array("Q", accumulate(map(len, parts)))
    cap = 4096
    while True:
        out = mor_ffi.ctypes.create_string_buffer(cap)
        n = _plot(*mor_ffi.view(data), *mor_ffi.view(ends), *limits, offset, int(form[2] or 0), int(form[3]),
                  text, len(text), *mor_ffi.view(text_ends), out, cap)
        if n < 0:
            mor_ffi.refuse("asciichartpy_plot", n)
        if n == 0:
            _lib.check()
        if n <= cap:
            return mor_ffi.ctypes.string_at(out, n).decode()
        cap = n
