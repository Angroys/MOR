"""vaderSentiment in Blood: `SentimentIntensityAnalyzer().polarity_scores(text)`."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("vaderSentiment")
_polarity = _lib.scalar("vader_polarity", "[u8] mut[f64]")
_Four = ctypes.c_double * 4


class _Letters(dict):
    """The rules only ask whether a character is a space, a capital or a small letter. Emoji stay as they are, and so
    do all characters that are neither, because no word of the lexicon has other letters than a to z."""

    def __missing__(self, code):
        c = chr(code)
        if code < 128:
            r = c
        elif c.isspace():
            r = "\t"
        elif c.lower() < "\x80" and len(c.lower()) == 1:
            r = c.lower().upper()  # the Kelvin sign
        elif 0xD800 <= code < 0xE000:
            r = "\xa4"
        elif code in _LETTER_EMOJI:
            r = c
        elif c.isupper():
            r = "\xc0"
        else:
            r = "\xe0" if c.islower() or c.istitle() else "\xa4" if c in "\xd7\xf7" else c
        self[code] = r
        return r


_LETTER_EMOJI = {0x2139, 0x24C2, 0x1F170, 0x1F171, 0x1F17E, 0x1F17F}  # emoji that Python counts as letters
_letters = _Letters()


class SentimentIntensityAnalyzer:
    def __init__(self, lexicon_file="vader_lexicon.txt", emoji_lexicon="emoji_utf8_lexicon.txt"):
        if lexicon_file != "vader_lexicon.txt" or emoji_lexicon != "emoji_utf8_lexicon.txt":
            raise mor_ffi.Unsupported("only the lexicon of the library")

    def polarity_scores(self, text):
        if not isinstance(text, str):
            raise mor_ffi.Unsupported("text must be a str")
        data = (text if text.isascii() else text.translate(_letters)).encode()
        out = _Four()
        _polarity(data, len(data), out, 4)
        neg, neu, pos, compound = out
        return {"neg": round(neg, 3), "neu": round(neu, 3), "pos": round(pos, 3), "compound": round(compound, 4)}
