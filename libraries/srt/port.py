"""srt in Blood: `parse`, `compose`, `sort_and_reindex` and the times of SRT subtitles."""
import array
import functools
import io
import struct
from datetime import timedelta

import mor_ffi

_lib = mor_ffi.Library("srt")
_parse = _lib.bytes_out("srt_parse", "[u8] bool", lambda n: n * 2 + 1024)
_time = _lib.scalar("srt_time", "[u8]")
_compose = _lib.bytes_out("srt_compose", "[u8] [i64] [u8] i64 bool bool", lambda n: n * 2 + 1024)
_order = _lib.scalar("srt_order", "[u8] [i64] bool mut[i64]")
_legal = _lib.bytes_out("srt_legal", "[u8]", lambda n: n)
_stamp = _lib.function("srt_stamp", "i64 mut[u8]")


class SRTParseError(Exception):
    def __init__(self, expected_start, actual_start, unmatched_content):
        super().__init__("Expected contiguous start of match or end of input at char %d, but started at char %d (unmatched content: %r)"
                         % (expected_start, actual_start, unmatched_content))
        self.expected_start = expected_start
        self.actual_start = actual_start
        self.unmatched_content = unmatched_content


class TimestampParseError(ValueError):
    pass


@functools.total_ordering
class Subtitle:
    def __init__(self, index, start, end, content, proprietary=""):
        self.index = index
        self.start = start
        self.end = end
        self.content = content
        self.proprietary = proprietary

    def __hash__(self):
        return hash(frozenset(vars(self).items()))

    def __eq__(self, other):
        return vars(self) == vars(other)

    def __lt__(self, other):
        return (self.start, self.end, self.index) < (other.start, other.end, other.index)

    def __repr__(self):
        return "%s(%s)" % (type(self).__name__, ", ".join("%s=%r" % item for item in vars(self).items()))

    def to_srt(self, strict=True, eol="\n"):
        return compose([self], reindex=False, strict=strict, eol=eol)


def _encode(text):
    return text.encode("utf-8", "surrogatepass")


def make_legal_content(content):
    return _legal(_encode(content)).decode("utf-8", "surrogatepass")


def _micro(t):
    return (t.days * 86400 + t.seconds) * 1000000 + t.microseconds


def _whole(value):
    if not -1 << 63 <= value < 1 << 63:
        raise mor_ffi.Unsupported("the number is too large")
    return value


def timedelta_to_srt_timestamp(timedelta_timestamp):
    out = (mor_ffi.ctypes.c_char * 40)()
    return out[:_stamp(_whole(_micro(timedelta_timestamp)), out, 40)].decode("ascii")


def srt_timestamp_to_timedelta(timestamp):
    data = _encode(timestamp)
    ms = _time(data, len(data))
    if ms < 0:
        if ms == -2:
            raise mor_ffi.Unsupported("the time is too large")
        raise TimestampParseError(f"Unparseable timestamp: {timestamp}")
    return timedelta(0, 0, 0, ms)


def parse(srt, ignore_errors=False):
    if isinstance(srt, io.IOBase):
        srt = srt.read()
    blob = _parse(_encode(srt), bool(ignore_errors))
    count, bad, first, last = struct.unpack_from("<4q", blob)
    end = 32 + 48 * count
    text = blob[end:].decode("utf-8", "surrogatepass")
    at = 0
    for has_index, index, start, stop, note, size in struct.iter_unpack("<6q", blob[32:end]):
        body = at + note
        note, at = at, body + size
        yield Subtitle(index if has_index else None, timedelta(0, 0, 0, start), timedelta(0, 0, 0, stop), text[body:at], text[note:body])
    if bad:
        raise SRTParseError(first, last, srt[first:last])


def _pack(subtitles):
    """Four numbers for each subtitle, and their texts with a NUL after each."""
    numbers, texts = [], []
    for s in subtitles:
        a, b, index = s.start, s.end, s.index
        numbers += ((a.days * 86400 + a.seconds) * 1000000 + a.microseconds, (b.days * 86400 + b.seconds) * 1000000 + b.microseconds,
                    index or 0, (index is not None) + 2 * (s.proprietary is None))
        # The original writes the word None if there is no note.
        texts += ("None" if s.proprietary is None else s.proprietary, s.content)
    texts.append("")
    try:
        return _encode("\0".join(texts)), array.array("q", numbers)
    except OverflowError:
        raise mor_ffi.Unsupported("a time or an index is too large") from None


def sort_and_reindex(subtitles, start_index=1, in_place=False, skip=True):
    subtitles = list(subtitles)
    text, numbers = _pack(subtitles)
    order = array.array("q", bytes(8 * len(subtitles)))
    n = _order(text, len(text), *mor_ffi.view(numbers), bool(skip), *mor_ffi.view(order))
    if n < 0:
        raise mor_ffi.Unsupported("subtitles with a NUL, or with and without an index at the same time")
    for index, place in enumerate(order[:n], start_index):
        subtitle = subtitles[place]
        if not in_place:
            subtitle = Subtitle(**vars(subtitle))
        subtitle.index = index
        yield subtitle


def compose(subtitles, reindex=True, start_index=1, strict=True, eol=None, in_place=False):
    if in_place and reindex:
        subtitles, reindex = list(sort_and_reindex(subtitles, start_index, True)), False
    text, numbers = _pack(subtitles)
    end = _encode("\n" if eol is None else eol)
    return _compose(text, *mor_ffi.view(numbers), end, len(end), _whole(start_index), bool(reindex), bool(strict)).decode("utf-8", "surrogatepass")
