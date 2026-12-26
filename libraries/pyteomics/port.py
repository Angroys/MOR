"""Pyteomics in Blood: `fast_mass`, `cleave`, `icleave`, `xcleave` and `num_sites`."""
import array
import re
import warnings

import mor_ffi

_lib = mor_ffi.Library("pyteomics")
_residues = _lib.scalar("pyteo_residues", "[u8] mut[f64]")
_cleave = _lib.scalar("pyteo_cleave", "[u8] [u8] [u8] u64 u64 i64 bool mut[u32]")
_view = mor_ffi.view
_WATER, _PROTON = 18.0105646837, 1.00727646677

# What each ion type adds to the mass, and the cleavage rules, are from Pyteomics (Apache-2.0).
_ION = {
    'M': 0,
    'M-H2O': -18.0105646837,
    'M-NH3': -17.02654910101,
    'a': -46.005479303259996,
    'a+1': -44.99765427119,
    'a-H2O': -64.01604398696,
    'a-NH3': -63.032028404269994,
    'b': -18.0105646837,
    'b-H2O': -36.0211293674,
    'b-NH3': -35.03711378471,
    'c': -0.9840155826899988,
    'c-1': -1.9918406147599992,
    'c-dot': 0.023809449380001624,
    'c+1': 0.023809449380001624,
    'c+2': 1.0316344814500003,
    'c-H2O': -18.994580266390003,
    'c-NH3': -18.0105646837,
    'x': 25.97926455542,
    'x+1': 26.987089587489997,
    'x-H2O': 7.96869987172,
    'x-NH3': 8.952715454409999,
    'y': 0,
    'y-H2O': -18.0105646837,
    'y-NH3': -17.02654910101,
    'z-1': -18.03437413308,
    'z': -17.02654910101,
    'z-dot': -16.01872406894,
    'z+1': -16.01872406894,
    'z+2': -15.01089903687,
    'z+3': -14.0030740048,
    'z-H2O': -35.03711378471,
    'z-NH3': -34.05309820202,
}

expasy_rules = {
    'arg-c': r"R",
    'asp-n': r"\w(?=D)",
    'bnps-skatole': r"W",
    'caspase 1': r"(?<=[FWYL]\w[HAT])D(?=[^PEDQKR])",
    'caspase 2': r"(?<=DVA)D(?=[^PEDQKR])",
    'caspase 3': r"(?<=DMQ)D(?=[^PEDQKR])",
    'caspase 4': r"(?<=LEV)D(?=[^PEDQKR])",
    'caspase 5': r"(?<=[LW]EH)D",
    'caspase 6': r"(?<=VE[HI])D(?=[^PEDQKR])",
    'caspase 7': r"(?<=DEV)D(?=[^PEDQKR])",
    'caspase 8': r"(?<=[IL]ET)D(?=[^PEDQKR])",
    'caspase 9': r"(?<=LEH)D",
    'caspase 10': r"(?<=IEA)D",
    'chymotrypsin high specificity': r"([FY](?=[^P]))|(W(?=[^MP]))",
    'chymotrypsin low specificity': r"([FLY](?=[^P]))|(W(?=[^MP]))|(M(?=[^PY]))|(H(?=[^DMPW]))",
    'clostripain': r"R",
    'cnbr': r"M",
    'enterokinase': r"(?<=[DE]{3})K",
    'factor xa': r"(?<=[AFGILTVM][DE]G)R",
    'formic acid': r"D",
    'glutamyl endopeptidase': r"E",
    'granzyme b': r"(?<=IEP)D",
    'hydroxylamine': r"N(?=G)",
    'iodosobenzoic acid': r"W",
    'lysc': r"K",
    'ntcb': r"\w(?=C)",
    'pepsin ph1.3': r"((?<=[^HKR][^P])[^R](?=[FL][^P]))|((?<=[^HKR][^P])[FL](?=\w[^P]))",
    'pepsin ph2.0': r"((?<=[^HKR][^P])[^R](?=[FLWY][^P]))|((?<=[^HKR][^P])[FLWY](?=\w[^P]))",
    'proline endopeptidase': r"(?<=[HKR])P(?=[^P])",
    'proteinase k': r"[AEFILTVWY]",
    'staphylococcal peptidase i': r"(?<=[^E])E",
    'thermolysin': r"[^DE](?=[AFILMV][^P])",
    'thrombin': r"((?<=G)R(?=G))|((?<=[AFGILTVM][AFGILTVWA]P)R(?=[^DE][^DE]))",
    'trypsin': r"([KR](?=[^P]))|((?<=W)K(?=P))|((?<=M)R(?=P))",
    'trypsin_exception': r"((?<=[CD])K(?=D))|((?<=C)K(?=[HY]))|((?<=C)R(?=K))|((?<=R)R(?=[HR]))",
}


class PyteomicsError(Exception):
    pass


def _ascii(sequence):
    if not isinstance(sequence, str) or not sequence.isascii():
        raise mor_ffi.Unsupported("only text with ASCII letters is covered")
    return sequence.encode()


def fast_mass(sequence, ion_type=None, charge=None, absolute=True, **kwargs):
    if kwargs:
        raise mor_ffi.Unsupported(f"not covered: {', '.join(kwargs)}")
    out = array.array("d", (0.0,))
    data = _ascii(sequence)
    if not _residues(data, len(data), *_view(out)):
        raise PyteomicsError("No mass data for a residue in " + sequence)
    mass = out[0] + _WATER
    if ion_type:
        if ion_type not in _ION:
            raise PyteomicsError(f"Unknown ion type: {ion_type}")
        if ion_type in ("z+1", "z+2", "z+3"):
            warnings.warn("The compositions of z+1, z+2 and z+3 ions have been changed in Pyteomics v5.0.")
        mass += _ION[ion_type]
    if charge:
        mass = (mass + _PROTON * charge) / charge
        if charge < 0 and absolute:
            mass = -mass
    return mass


def _spans(sequence, rule, missed_cleavages=0, min_length=None, max_length=None, semi=False, exception=None, regex=False):
    if not isinstance(rule, str) or not (exception is None or isinstance(exception, str)):
        raise mor_ffi.Unsupported("compiled expressions are not covered")
    if not regex:
        if rule in expasy_rules:
            rule = expasy_rules[rule]
        elif re.search("[a-z]", rule.replace("\\w", "")):
            raise mor_ffi.Unsupported("this rule name is not covered")
    if exception is not None:
        exception = expasy_rules.get(exception, exception)
        if not exception:
            raise mor_ffi.Unsupported("an empty exception is not covered")
    if min_length is None:
        min_length = 1
    if max_length is None:
        max_length = len(sequence)
    if missed_cleavages < 0 or min_length < 1 or max_length < 0:
        raise mor_ffi.Unsupported("negative limits and a minimum length of 0 are not covered")
    data, rule, exception = _ascii(sequence), _ascii(rule), _ascii(exception or "")
    size = len(data) * (missed_cleavages + 1) // 2 + 16
    while True:
        out = array.array("I", bytes(4 * size))
        n = _cleave(*_view(data), *_view(rule), *_view(exception), min(missed_cleavages, len(data)), min_length, max_length,
                    bool(semi), *_view(out))
        if n < 0:
            mor_ffi.refuse("pyteo_cleave", n)
        if n <= size:
            return out[:n].tolist()
        size = n


def xcleave(sequence, *args, **kwargs):
    spans = _spans(sequence, *args, **kwargs)
    return [(i, sequence[i:i + n]) for i, n in zip(spans[::2], spans[1::2])]


def icleave(sequence, *args, **kwargs):
    return iter(xcleave(sequence, *args, **kwargs))


def cleave(sequence, *args, **kwargs):
    spans = _spans(sequence, *args, **kwargs)
    return {sequence[i:i + n] for i, n in zip(spans[::2], spans[1::2])}


def num_sites(sequence, rule, **kwargs):
    return len(_spans(sequence, rule, **kwargs)) // 2 - 1
