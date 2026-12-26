"""swalign in Blood: `LocalAlignment.align` with the scoring matrices of the original."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("swalign")
_align = _lib.scalar("swalign_align", "[u8] [u8] [f64] [f64] mut[f64] mut[u32]")
_view = mor_ffi.view
_OPS = " MIDX"


def _score_of_wildcard(wildcard, plain, value):
    """The table with `value` for each pair that has a letter of `wildcard`."""
    if wildcard:
        for c in map(ord, wildcard):
            if c < 128:
                for k in range(128):
                    plain[c * 128 + k] = plain[k * 128 + c] = value
    return plain


class IdentityScoringMatrix:
    def __init__(self, match=1, mismatch=-1):
        self.match, self.mismatch = match, mismatch

    def score(self, one, two, wildcard=None):
        if wildcard and (one in wildcard or two in wildcard):
            return self.match
        return self.match if one == two else self.mismatch

    def _key(self):
        return self.match, self.mismatch

    def _table(self, wildcard):
        table = array.array("d", [self.mismatch]) * (128 * 128)
        for i in range(128):
            table[i * 129] = self.match
        return _score_of_wildcard(wildcard, table, self.match)


NucleotideScoringMatrix = IdentityScoringMatrix


class ScoringMatrix:
    def __init__(self, filename=None, text=None, wildcard_score=0):
        assert filename or text
        if filename:
            with open(filename) as f:
                text = f.read()
        self.scores, self.bases, self.wildcard_score = [], None, wildcard_score
        for line in text.splitlines():
            if line.startswith("#") or not line.strip():
                continue
            if not self.bases:
                self.bases = line.split()
                self.base_count = len(self.bases)
            else:
                self.scores += [float(x) for x in line.split()[1:]]

    def score(self, one, two, wildcard=None):
        if self.wildcard_score and wildcard and (one in wildcard or two in wildcard):
            return self.wildcard_score
        i = j = 0
        for k, b in enumerate(self.bases):
            i, j = k if b == one else i, k if b == two else j
        return self.scores[i * self.base_count + j]

    def _key(self):
        return tuple(self.scores), tuple(self.bases or ()), self.wildcard_score

    def _table(self, wildcard):
        n = len(self.bases or ())
        if not n or len(self.scores) < n * n:
            raise mor_ffi.Unsupported("the scoring matrix needs a full row for each letter")
        where = {b: i for i, b in enumerate(self.bases)}
        index = [where.get(chr(c), 0) for c in range(128)]  # an unknown letter counts as the first one, as in swalign
        rows = {i: array.array("d", [self.scores[i * n + j] for j in index]) for i in set(index)}
        table = array.array("d", b"".join([rows[i] for i in index]))
        return _score_of_wildcard(wildcard, table, self.wildcard_score) if self.wildcard_score else table


class Alignment:
    def __init__(self, query, ref, q_pos, r_pos, cigar, score, matches, ref_name, query_name, rc, globalalign, wildcard):
        self.orig_query, self.orig_ref = query, ref
        self.query, self.ref = query.upper(), ref.upper()
        self.q_pos, self.r_pos, self.cigar, self.score = q_pos, r_pos, cigar, score
        self.r_name, self.q_name, self.rc = ref_name, query_name, rc
        self.globalalign, self.wildcard = globalalign, wildcard
        self.r_offset, self.r_region = 0, None
        total = sum(n for n, _ in cigar)
        self.matches, self.mismatches = matches, total - matches
        self.q_end = q_pos + sum(n for n, op in cigar if op != "D")
        self.r_end = r_pos + sum(n for n, op in cigar if op != "I")
        self.identity = matches / total if total else 0

    def set_ref_offset(self, ref, offset, region):
        self.r_name, self.r_offset, self.r_region = ref, offset, region

    @property
    def cigar_str(self):
        return "".join(f"{n}{op}" for n, op in self.cigar)

    @property
    def extended_cigar_str(self):
        q, r, runs = self.q_pos, self.r_pos, []
        for n, op in self.cigar:
            if op == "M":
                ops = ["M" if a == b else "X" for a, b in zip(self.query[q:q + n], self.ref[r:r + n])]
            else:
                ops = [op] * n
            q, r = q + n * (op != "D"), r + n * (op != "I")
            for o in ops:
                if runs and runs[-1][1] == o:
                    runs[-1][0] += 1
                else:
                    runs.append([1, o])
        return "".join(f"{n}{op}" for n, op in runs)


class LocalAlignment:
    def __init__(self, scoring_matrix, gap_penalty=-1, gap_extension_penalty=-1, gap_extension_decay=0.0,
                 prefer_gap_runs=True, verbose=False, globalalign=False, wildcard=None, full_query=False):
        if verbose:
            raise mor_ffi.Unsupported("verbose output is not covered")
        self.scoring_matrix = scoring_matrix
        self.gap_penalty, self.gap_extension_penalty = gap_penalty, gap_extension_penalty
        self.gap_extension_decay, self.prefer_gap_runs = gap_extension_decay, prefer_gap_runs
        self.globalalign, self.full_query, self.wildcard = globalalign, full_query, wildcard
        self._key = self._scores = None

    def align(self, ref, query, ref_name="", query_name="", rc=False):
        matrix = self.scoring_matrix
        if type(matrix) not in (IdentityScoringMatrix, ScoringMatrix):
            raise mor_ffi.Unsupported("only the two scoring matrices of this module are covered")
        key = (matrix._key(), self.wildcard)
        if key != self._key:
            self._scores, self._key = matrix._table(self.wildcard), key
        options = array.array("d", [self.gap_penalty, self.gap_extension_penalty, self.gap_extension_decay or 0,
                                    bool(self.prefer_gap_runs), bool(self.globalalign), bool(self.full_query)])
        if not all(map(math.isfinite, options)):
            raise mor_ffi.Unsupported("penalties must be finite")
        if not (ref.isascii() and query.isascii()):
            raise mor_ffi.Unsupported("only ASCII letters are covered")
        info, cigar = array.array("d", bytes(32)), array.array("I", bytes(8 * (len(ref) + len(query) + 1)))
        n = _align(*_view(ref.upper().encode()), *_view(query.upper().encode()), *_view(self._scores), *_view(options),
                   *_view(info), *_view(cigar))
        row, col, score, matches = info
        found = [(cigar[i], _OPS[cigar[i + 1]]) for i in range(0, n, 2)]
        return Alignment(query, ref, int(row), int(col), found, int(score) if score.is_integer() else score, int(matches),
                         ref_name, query_name, rc, self.globalalign, self.wildcard)
