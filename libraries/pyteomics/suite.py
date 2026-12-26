import random
import warnings

from pyteomics import mass, parser
import mor_ffi

warnings.simplefilter("ignore")
port = mor_ffi.load("pyteomics")
TOLERANCE = 1e-13

LIBRARY = {
    "topic": "science",
    "purpose": "Peptide masses and protein digestion",
    "license": "Apache-2.0",
    "url": "https://github.com/levitsky/pyteomics",
    "covers": "`mass.fast_mass` with ion types and charges, and `parser.cleave`, `icleave`, `xcleave` and `num_sites` with all "
              "rules of `expasy_rules`",
    "limits": "One-letter sequences only. Of your own rules, only simple ones work: one residue with fixed text before and after "
              "it. The `psims_rules` names, your own mass tables, modifications, file formats and everything else are missing. "
              "The original remembers earlier results of `cleave`, and the port does not. Masses may differ in the last digits (1e-13), because newer Python versions add numbers differently.",
}
LETTERS = "ACDEFGHIKLMNPQRSTVWY"


def protein(rng, n, letters=LETTERS):
    return "".join(rng.choice(letters) for _ in range(n))


def cases():
    rng = random.Random(1)
    for i in range(150):
        s = protein(rng, rng.randrange(0, 40), rng.choice([LETTERS, LETTERS + "UOJ", LETTERS + "B", LETTERS + "a-"]))
        k = {"ion_type": rng.choice([None, *mass.std_ion_comp, "q"]), "charge": rng.choice([None, 0, 1, 2, 3, -1, -2]),
             "absolute": rng.random() < 0.7}
        yield f"mass {s} {k}", lambda: mass.fast_mass(s, **k), lambda: port.fast_mass(s, **k)
    for name in parser.expasy_rules:
        for _ in range(12):
            s = protein(rng, rng.randrange(0, 60), rng.choice([LETTERS, "DEVALKRPW", "KRPWMCDHY", "FLWYPGHR", "IETDLHQV"]))
            k = {"missed_cleavages": rng.choice([0, 0, 1, 2, 9]), "semi": rng.random() < 0.3,
                 "min_length": rng.choice([None, 1, 3, 6]), "max_length": rng.choice([None, 0, 4, 10, 100]),
                 "exception": rng.choice([None, None, "trypsin_exception", "[KR](?=D)"])}
            yield f"xcleave {name} {s} {k}", lambda: parser.xcleave(s, name, **k), lambda: port.xcleave(s, name, **k)
            yield f"cleave {name} {s} {k}", lambda: parser.cleave(s, name, **k), lambda: port.cleave(s, name, **k)
            yield f"sites {name} {s}", lambda: parser.num_sites(s, name), lambda: port.num_sites(s, name)
    for rule in ["K", "[KR]", "K|R", "(?<=A)K", r"\w(?=K)", "K+", "(?<=K)", ".", "[A-K]", "Trypsin", ""]:
        s = protein(rng, 50)
        yield f"rule {rule}", lambda: parser.xcleave(s, rule, regex=True), lambda: port.xcleave(s, rule, regex=True)


def benches():
    rng = random.Random(2)
    proteins = [protein(rng, 500) for _ in range(20)]
    peptides = [protein(rng, 12) for _ in range(500)]
    # The original remembers the results of `cleave`, so `xcleave` shows the time for a new protein.
    yield ("Digest 20 new proteins with trypsin", lambda: [parser.xcleave(s, "trypsin", 2) for s in proteins],
           lambda: [port.xcleave(s, "trypsin", 2) for s in proteins])
    yield ("Semi-specific digestion of a new protein",
           lambda: parser.xcleave(proteins[0], "trypsin", semi=True, min_length=6, max_length=30),
           lambda: port.xcleave(proteins[0], "trypsin", semi=True, min_length=6, max_length=30))
    yield ("Masses of 500 peptides, one call each", lambda: [mass.fast_mass(p, charge=2) for p in peptides],
           lambda: [port.fast_mass(p, charge=2) for p in peptides])
    yield ("Digest the same protein again", lambda: parser.cleave(proteins[0], "trypsin"),
           lambda: port.cleave(proteins[0], "trypsin"))
