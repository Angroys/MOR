"""subword-nmt in Blood: `BPE` with `segment`, `segment_tokens` and `process_line`."""
import array
import re

import mor_ffi

_lib = mor_ffi.Library("subword-nmt")
_build = _lib.scalar("subword_build", "[u8] u32 mut[u32]")
_segment = _lib.bytes_out("subword_segment", "[u8] [u32] u8 [u8]", lambda n: n * 4 + 64)
_GAP = "\x1f"


class BPE:
    def __init__(self, codes, merges=-1, separator="@@", vocab=None, glossaries=None):
        if vocab or glossaries:
            raise mor_ffi.Unsupported("a vocabulary and glossaries are not covered")
        codes.seek(0)
        first = codes.readline()
        self.version = (0, 1)
        if first.startswith("#version:"):
            self.version = tuple(map(int, re.sub(r"(\.0+)*$", "", first.split()[-1]).split(".")))
        else:
            codes.seek(0)
        lines = codes.read().rstrip("\n").split("\n")
        lines = [line.strip("\r\n ") for line in (lines if merges == -1 else lines[:max(merges, 0)])]
        for i, line in enumerate(lines):
            if line.count(" ") != 1:
                raise ValueError(f"invalid line {i + 1} in the BPE codes: {line}")
        if self.version not in ((0, 1), (0, 2)):
            raise NotImplementedError(f"version {self.version}")
        self.separator = separator
        self._separator = separator.encode()
        text = "\n".join(lines).encode()
        size = 16 * len(lines) + 64
        while True:
            self._model = array.array("I", bytes(4 * size))
            size = _build(text, len(text), self.version[1], *mor_ffi.view(self._model))
            if size <= len(self._model):
                break
        del self._model[size:]
        self._view = mor_ffi.view(self._model)

    def _run(self, text, gap, dropout):
        if dropout:
            raise mor_ffi.Unsupported("dropout is not covered")
        try:
            data = text.encode()
        except UnicodeEncodeError:
            raise mor_ffi.Unsupported("text with surrogates is not covered") from None
        return _segment(data, *self._view, ord(gap), self._separator, len(self._separator)).decode()

    def segment(self, sentence, dropout=0):
        return self._run(sentence.strip("\r\n "), " ", dropout)

    def segment_tokens(self, tokens, dropout=0):
        text = _GAP.join(tokens)
        if text.count(_GAP) != max(len(tokens) - 1, 0) or _GAP in self.separator:
            raise mor_ffi.Unsupported("the character U+001F is not covered")
        done = self._run(text, _GAP, dropout)
        return done.split(_GAP) if done else []

    def process_line(self, line, dropout=0):
        start = len(line) - len(line.lstrip("\r\n "))
        end = len(line) - len(line.rstrip("\r\n "))
        return line[:start] + self.segment(line, dropout) + (line[-end:] if end and end != len(line) else "")
