import random

import swalign
import mor_ffi

port = mor_ffi.load("swalign")
TOLERANCE = 1e-12

LIBRARY = {
    "topic": "science",
    "purpose": "Alignment of DNA and protein sequences",
    "license": "BSD-3-Clause",
    "url": "https://github.com/mbreese/swalign",
    "covers": "`LocalAlignment.align` (local, global and full query, with gap runs, decay and wildcards), "
              "`NucleotideScoringMatrix`, `ScoringMatrix` and the numbers and cigar texts of an `Alignment`",
    "limits": "ASCII letters only. No `dump`, `match` or `verbose` output, no FASTA reader and no scoring classes of your own. "
              "A whole score is an int, also where the original gives a float. Scores may differ in the last digits (1e-12).",
}

PROTEIN = """# made up
   A  R  N  D
A  4 -1 -2 -2
R -1  5  0 -2
N -2  0  6  1
D -2 -2  1  6.5
"""


def values(a):
    return (a.q_pos, a.q_end, a.r_pos, a.r_end, a.cigar, a.score, a.matches, a.mismatches, a.identity, a.cigar_str,
            a.extended_cigar_str, a.query, a.ref, a.q_name, a.r_name, a.rc)


def text(rng, letters, n):
    return "".join(rng.choice(letters) for _ in range(n))


def related(rng, letters, source):
    out = []
    for c in source:
        x = rng.random()
        if x < 0.1:
            out.append(rng.choice(letters))
        elif x < 0.17:
            out += [c] + [rng.choice(letters)] * rng.randrange(1, 4)
        elif x > 0.08 + 0.12:
            out.append(c)
    return "".join(out)


def cases():
    rng = random.Random(1)
    pairs = [("", ""), ("A", ""), ("", "A"), ("A", "A"), ("A", "C"), ("ACACACTA", "AGCACACA"), ("acgt", "ACgt"), ("NNN", "ACG")]
    for _ in range(60):
        letters = rng.choice(["ACGT", "ACGTN", "ARND", "ACGTacgt", "AR ?"])
        ref = text(rng, letters, rng.randrange(1, 40))
        pairs.append((ref, related(rng, letters, ref[rng.randrange(len(ref)):])))
    for ref, query in pairs:
        for _ in range(5):
            matrix = rng.choice([("NucleotideScoringMatrix", (), {}), ("NucleotideScoringMatrix", (2, -1), {}),
                                 ("IdentityScoringMatrix", (1.5, -0.7), {}), ("ScoringMatrix", (None, PROTEIN), {}),
                                 ("ScoringMatrix", (None, PROTEIN), {"wildcard_score": 3})])
            options = {"gap_penalty": rng.choice([-1, -2, -0.3, 0]), "gap_extension_penalty": rng.choice([-1, -0.5, -2]),
                       "gap_extension_decay": rng.choice([0, 0, 0.1, 0.25]), "prefer_gap_runs": rng.random() < 0.8,
                       "globalalign": rng.random() < 0.25, "full_query": rng.random() < 0.25,
                       "wildcard": rng.choice([None, None, "N", "?R"])}

            def run(module):
                name, a, k = matrix
                return values(module.LocalAlignment(getattr(module, name)(*a, **k), **options).align(ref, query, "r", "q", True))
            yield f"{ref} {query} {matrix[0]} {options}", lambda: run(swalign), lambda: run(port)
    yield "no matrix", lambda: swalign.ScoringMatrix(), lambda: port.ScoringMatrix()


def benches():
    rng = random.Random(2)
    ref = text(rng, "ACGT", 300)
    query = related(rng, "ACGT", ref[50:200])
    a = swalign.LocalAlignment(swalign.NucleotideScoringMatrix(2, -1))
    b = port.LocalAlignment(port.NucleotideScoringMatrix(2, -1))
    yield (f"Find a read of {len(query)} letters in 300", lambda: values(a.align(ref, query)), lambda: values(b.align(ref, query)))
    yield "Align 5 letters with 8", lambda: values(a.align("ACGTACGT", "GTACG")), lambda: values(b.align("ACGTACGT", "GTACG"))
    yield ("The same with a new scoring matrix",
           lambda: values(swalign.LocalAlignment(swalign.ScoringMatrix(text=PROTEIN)).align("ARNDARND", "NDARN")),
           lambda: values(port.LocalAlignment(port.ScoringMatrix(text=PROTEIN)).align("ARNDARND", "NDARN")))
