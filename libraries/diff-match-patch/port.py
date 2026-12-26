"""diff-match-patch in Blood: `diff_main`, the two cleanups and `diff_levenshtein`."""
import array

import mor_ffi

_lib = mor_ffi.Library("diff-match-patch")
_main = _lib.function("diff_match_patch_main", "[u32] [u32] bool f64 mut[u32]")
_cleanup = _lib.function("diff_match_patch_cleanup", "[u32] f64 mut[u32]")
_CODES = {0: 0, 1: 1, -1: 2}
_OPS = (0, 1, -1)


def _run(function, args, size):
    while True:
        out = (mor_ffi.ctypes.c_uint32 * size)()
        n = function(*args, out, size)
        if n == 0:
            _lib.check()
        if n < 0:
            mor_ffi.refuse("diff_match_patch", n)
        if n <= size:
            break
        size = n
    count = out[0]
    at = 1 + 2 * count
    head = out[1:at]
    text = memoryview(out).cast("B")[4 * at:4 * n].tobytes().decode("utf-32-le", "surrogatepass")
    diffs = []
    at = 0
    for i in range(0, 2 * count, 2):
        end = at + head[i + 1]
        diffs.append((_OPS[head[i]], text[at:end]))
        at = end
    return diffs


class diff_match_patch:
    DIFF_DELETE = -1
    DIFF_INSERT = 1
    DIFF_EQUAL = 0

    def __init__(self):
        self.Diff_Timeout = 1.0
        self.Diff_EditCost = 4

    def diff_main(self, text1, text2, checklines=True, deadline=None):
        if text1 is None or text2 is None:
            raise ValueError("Null inputs. (diff_main)")
        if deadline is not None:
            raise mor_ffi.Unsupported("a deadline. Set Diff_Timeout instead")
        if not (isinstance(text1, str) and isinstance(text2, str)):
            raise mor_ffi.Unsupported("inputs that are not text")
        a, b = (t.encode("utf-32-le", "surrogatepass") for t in (text1, text2))
        return _run(_main, (a, len(text1), b, len(text2), bool(checklines), self.Diff_Timeout), 3 * (len(text1) + len(text2)) + 16)

    def _clean(self, diffs, cost):
        if any(op not in _CODES for op, _ in diffs):
            raise mor_ffi.Unsupported("other operations")
        text = "".join([text for _, text in diffs])
        head = array.array("I", [len(diffs)])
        for op, part in diffs:
            head.append(_CODES[op])
            head.append(len(part))
        data = head.tobytes() + text.encode("utf-32-le", "surrogatepass")
        diffs[:] = _run(_cleanup, (data, len(data) // 4, cost), 2 * len(text) + 4 * len(diffs) + 16)

    def diff_cleanupSemantic(self, diffs):
        self._clean(diffs, -1.0)

    def diff_cleanupEfficiency(self, diffs):
        self._clean(diffs, max(self.Diff_EditCost, 0))

    def diff_levenshtein(self, diffs):
        total = insertions = deletions = 0
        for op, text in diffs:
            if op == 1:
                insertions += len(text)
            elif op == -1:
                deletions += len(text)
            else:
                total += max(insertions, deletions)
                insertions = deletions = 0
        return total + max(insertions, deletions)
