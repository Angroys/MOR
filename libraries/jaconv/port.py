"""jaconv in Blood: conversion between hiragana, katakana, half-width and full-width characters and letters."""
import ctypes

import mor_ffi

_lib = mor_ffi.Library("jaconv")
_convert = _lib.function("jaconv_convert", "[u8] [u8] u32 u32 mut[u8]")
_alphabet = _lib.bytes_out("jaconv_alphabet", "[u8]", lambda n: 2 * n + 16)


def _run(text, ignore, task, kinds=0):
    data = text.encode("utf-8", "surrogatepass")
    skip = ignore.encode("utf-8", "surrogatepass") if ignore else b""
    size = 3 * len(data) + 16
    out = (ctypes.c_char * size)()
    n = _convert(data, len(data), skip, len(skip), task, kinds, out, size)
    if n < 0:
        raise KeyError("`ignore` has a character that this function does not convert")
    if n == 0:
        _lib.check()
    return ctypes.string_at(out, n).decode("utf-8", "surrogatepass")


def hira2kata(text, ignore=""):
    return _run(text, ignore, 0)


def hira2hkata(text, ignore=""):
    return _run(text, ignore, 1)


def kata2hira(text, ignore=""):
    return _run(text, ignore, 2)


def enlarge_smallkana(text, ignore=""):
    return _run(text, ignore, 3)


def _kinds(kana, ascii, digit):
    return (1 if kana else 0) | (2 if ascii else 0) | (4 if digit else 0)


def h2z(text, ignore="", kana=True, ascii=False, digit=False):
    return _run(text, ignore, 4, _kinds(kana, ascii, digit))


def z2h(text, ignore="", kana=True, ascii=False, digit=False):
    return _run(text, ignore, 5, _kinds(kana, ascii, digit))


hankaku2zenkaku = han2zen = h2z
zenkaku2hankaku = zen2han = z2h


def kana2alphabet(text):
    return _alphabet(text.encode("utf-8", "surrogatepass")).decode("utf-8", "surrogatepass")


def kata2alphabet(text):
    return kana2alphabet(kata2hira(text))
