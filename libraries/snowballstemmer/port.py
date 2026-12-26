"""snowballstemmer in Blood: `stemmer("english")` with `stemWord` and `stemWords`."""
import mor_ffi

_lib = mor_ffi.Library("snowballstemmer")
_stem = _lib.bytes_out("snowballstemmer_stem", "[u8]", lambda n: n + 16)


def algorithms():
    return ["english"]


def stemmer(lang):
    if lang.lower() != "english":
        raise mor_ffi.Unsupported("only English is covered")
    return EnglishStemmer()


class EnglishStemmer:
    def stemWord(self, word):
        return self.stemWords([word])[0]

    def stemWords(self, words):
        words = list(words)
        if not words:
            return []
        text = "\n".join(words)
        if text.count("\n") != len(words) - 1:
            raise mor_ffi.Unsupported("line breaks are not covered")
        return _stem(text.encode("utf-8", "surrogatepass")).decode("utf-8", "surrogatepass").split("\n")
