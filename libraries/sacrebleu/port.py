"""sacrebleu in Blood: `corpus_bleu`, `sentence_bleu` and `raw_corpus_bleu`."""
import ctypes
import math
from collections.abc import Sequence

import mor_ffi

_lib = mor_ffi.Library("sacrebleu")
_count = _lib.scalar("sacrebleu_count", "[u8] u32 mut[u64]")
_tokenize = _lib.bytes_out("sacrebleu_tokenize", "[u8]")
_Ten = ctypes.c_uint64 * 10
_SMOOTH = {"none": None, "floor": 0.1, "add-k": 1, "exp": None}
_OTHER_TOKENIZERS = {"zh", "intl", "char", "ja-mecab", "ko-mecab", "spm", "flores101", "flores200", "spBLEU-1K"}


class BLEUScore:
    def __init__(self, score, counts, totals, precisions, bp, sys_len, ref_len):
        self.name = "BLEU"
        self.score, self.counts, self.totals, self.precisions = score, counts, totals, precisions
        self.bp, self.sys_len, self.ref_len = bp, sys_len, ref_len
        self.ratio = sys_len / ref_len if ref_len else 0
        self.prec_str = "/".join([f"{p:.1f}" for p in precisions])

    def format(self, width=2, score_only=False, signature="", is_json=False):
        if is_json:
            raise mor_ffi.Unsupported("is_json")
        score = f"{self.score:.{width}f}"
        if score_only:
            return score
        name = f"BLEU|{signature}" if signature else "BLEU"
        return (f"{name} = {score} {self.prec_str} (BP = {self.bp:.3f} ratio = {self.ratio:.3f} "
                f"hyp_len = {self.sys_len:d} ref_len = {self.ref_len:d})")

    def __repr__(self):
        return self.format()


def tokenize_13a(line):
    """The words of a line with one space between them, as the default tokenizer makes them."""
    return _tokenize(line.encode("utf-8", "surrogatepass")).decode("utf-8", "surrogatepass")


def _score(counts, smooth_method, smooth_value, effective_order):
    correct, total, sys_len, ref_len = counts[:4], counts[4:8], counts[8], counts[9]
    if smooth_value is None:
        smooth_value = _SMOOTH[smooth_method]
    bp = 1.0
    if sys_len < ref_len:
        bp = math.exp(1 - ref_len / sys_len) if sys_len > 0 else 0.0
    precisions = [0.0] * 4
    if not any(correct):
        return BLEUScore(0.0, correct, total, precisions, bp, sys_len, ref_len)
    halving, order = 1.0, 4
    for n in range(4):
        if smooth_method == "add-k" and n:
            correct[n] += smooth_value
            total[n] += smooth_value
        if total[n] == 0:
            break
        if effective_order:
            order = n + 1
        if correct[n]:
            precisions[n] = 100.0 * correct[n] / total[n]
        elif smooth_method == "exp":
            halving *= 2
            precisions[n] = 100.0 / (halving * total[n])
        elif smooth_method == "floor":
            precisions[n] = 100.0 * smooth_value / total[n]
    logs = [math.log(p) if p else -9999999999 for p in precisions[:order]]
    return BLEUScore(bp * math.exp(sum(logs) / order), correct, total, precisions, bp, sys_len, ref_len)


def _bleu(hypotheses, references, smooth_method, smooth_value, lowercase, tokenize, effective_order):
    if smooth_method not in _SMOOTH:
        raise AssertionError(f"Unknown smooth_method {smooth_method!r}")
    if tokenize in _OTHER_TOKENIZERS:
        raise mor_ffi.Unsupported(f"the tokenizer {tokenize}")
    marks = {None: 1, "13a": 1, "none": 0}[tokenize]
    parts = []
    for hyp, *refs in zip(hypotheses, *references):
        refs = [r for r in refs if r is not None]
        if not refs:
            raise mor_ffi.Unsupported("a segment without any reference")
        for line in (hyp, *refs):
            parts.append((line.lower() if lowercase else line).rstrip().encode("utf-8", "surrogatepass"))
            parts.append(b"\xff")
        parts.append(b"\xfe")
    if not parts:
        raise IndexError("no segments")
    data, out = b"".join(parts), _Ten()
    code = _count(data, len(data), marks, out, 10)
    if code < 0:
        mor_ffi.refuse("sacrebleu_count", code)
    return _score(out[:], smooth_method, smooth_value, effective_order)


def corpus_bleu(hypotheses, references, smooth_method="exp", smooth_value=None, force=False, lowercase=False,
                tokenize="13a", use_effective_order=False):
    if not isinstance(hypotheses, Sequence) or not isinstance(hypotheses[0], str) \
            or any(h is None for h in hypotheses):
        raise TypeError("BLEU: `hyps` should be a sequence of strings.")
    if references is None:
        raise RuntimeError("No references provided and the cache is empty.")
    if not isinstance(references, Sequence) or not isinstance(references[0], Sequence) \
            or not isinstance(references[0][0], (str, type(None))):
        raise TypeError("BLEU: `refs` should be a sequence of sequence of strings.")
    return _bleu(hypotheses, references, smooth_method, smooth_value, lowercase, tokenize, use_effective_order)


def raw_corpus_bleu(hypotheses, references, smooth_value=0.1):
    return corpus_bleu(hypotheses, references, "floor", smooth_value, True, False, "none", True)


def sentence_bleu(hypothesis, references, smooth_method="exp", smooth_value=None, lowercase=False, tokenize="13a",
                  use_effective_order=True):
    if not isinstance(hypothesis, str):
        raise TypeError("BLEU: The argument `hyp` should be a string.")
    if isinstance(references, str) or not isinstance(references, Sequence):
        raise TypeError("BLEU: The argument `refs` should be a sequence of strings.")
    if not isinstance(references[0], (str, type(None))):
        raise TypeError("BLEU: Each element of `refs` should be a string.")
    return _bleu([hypothesis], [[r] for r in references], smooth_method, smooth_value, lowercase, tokenize,
                 use_effective_order)
