"""BudouX in Blood: `Parser` with `parse` and `parse_boundaries`, and the four parsers with a model of the original."""
import array
import ctypes
import json
import pathlib

import mor_ffi

_lib = mor_ffi.Library("budoux")
_build = _lib.scalar("budoux_build", "[u32] [u32] [u32] [i64] mut[i64]")
_boundaries = _lib.scalar("budoux_boundaries", "[i64] [u32] mut[u32]")
_GROUPS = {name: i for i, name in enumerate(
    ["UW1", "UW2", "UW3", "UW4", "UW5", "UW6", "BW1", "BW2", "BW3", "TW1", "TW2", "TW3", "TW4"])}
_models = {}


class Parser:
    def __init__(self, model):
        self._model = {k: dict(v) for k, v in model.items()}
        rows = [(feature, _GROUPS.get(group, 99), score) for group, scores in self._model.items() for feature, score in scores.items()]
        if not all(type(score) is int and abs(score) < 1 << 40 for _, _, score in rows):
            raise mor_ffi.Unsupported("the scores must be whole numbers")
        text = array.array("I", "".join(row[0] for row in rows).encode("utf-32-le", "surrogatepass"))
        size = 16
        while size < 2 * len(rows):
            size *= 2
        self._table = array.array("q", bytes(8 * (1 + 7 * size)))
        view = mor_ffi.view
        self._view = view(self._table)
        if rows:
            sizes, groups = array.array("I", [len(row[0]) for row in rows]), array.array("I", [row[1] for row in rows])
            scores = array.array("q", [row[2] for row in rows])
            _build(*view(text), *view(sizes), *view(groups), *view(scores), *self._view)

    @property
    def model(self):
        return self._model

    def parse_boundaries(self, sentence):
        if sentence == "":
            return []
        n = len(sentence)
        out = (ctypes.c_uint32 * n)()
        count = _boundaries(*self._view, sentence.encode("utf-32-le", "surrogatepass"), n, out, n) - 1
        return out[:count]

    def parse(self, sentence):
        if sentence == "":
            return []
        chunks, start = [], 0
        for end in self.parse_boundaries(sentence):
            chunks.append(sentence[start:end])
            start = end
        chunks.append(sentence[start:])
        return chunks

    def translate_html_string(self, html, apply_style=True):
        raise mor_ffi.Unsupported("HTML is not covered")


def _load(name):
    if not _models:
        _models.update(json.loads(pathlib.Path(__file__).with_name("models.json").read_text("utf-8")))
    return Parser(_models[name])


def load_default_japanese_parser():
    return _load("ja")


def load_default_simplified_chinese_parser():
    return _load("zh-hans")


def load_default_traditional_chinese_parser():
    return _load("zh-hant")


def load_default_thai_parser():
    return _load("th")
