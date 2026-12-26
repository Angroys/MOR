"""python-barcode in Blood: the bars of EAN-8, EAN-13, EAN-14, JAN, Code 39, Code 128 and GS1-128."""
import mor_ffi

_lib = mor_ffi.Library("python-barcode")
_ean_checksum = _lib.scalar("barcode_ean_checksum", "[u8] bool")
_ean = _lib.bytes_out("barcode_ean", "[u8] bool bool", grow=lambda n: 7 * n + 16)
_code39_checksum = _lib.scalar("barcode_code39_checksum", "[u8]")
_code39 = _lib.bytes_out("barcode_code39", "[u8]", grow=lambda n: 16 * n + 32)
_allowed = _lib.scalar("barcode_code128_allowed", "[u8]")
_code128 = _lib.bytes_out("barcode_code128", "[u8] u32 bool", grow=lambda n: 22 * n + 64)


class BarcodeError(Exception):
    pass


class IllegalCharacterError(BarcodeError):
    pass


class NumberOfDigitsError(BarcodeError):
    pass


class WrongCountryCodeError(BarcodeError):
    pass


class _Barcode:
    def _no_writer(self, writer):
        if writer is not None:
            raise mor_ffi.Unsupported("writers are not covered, only the bars")

    def _no_image(self, *args, **kwargs):
        raise mor_ffi.Unsupported("images are not covered, only the bars")

    render = save = write = _no_image

    def to_ascii(self):
        return self.build()[0].replace("1", "X").replace("0", " ")

    def __repr__(self):
        return f"<{type(self).__name__}({self.get_fullcode()!r})>"


class EuropeanArticleNumber13(_Barcode):
    name = "EAN-13"
    digits = 12
    _from_left = _short = False

    def __init__(self, ean, writer=None, no_checksum=False, guardbar=False):
        self._no_writer(writer)
        base = ean[:self.digits]
        if not base.isdigit():
            raise IllegalCharacterError(f"EAN code can only contain numbers {ean}.")
        if len(ean) < self.digits:
            raise NumberOfDigitsError(f"EAN must have {self.digits} digits, received {len(ean)}.")
        if not ean[:self.digits + 1].isascii():
            raise mor_ffi.Unsupported("only the digits 0 to 9 are covered")
        if not no_checksum:
            last = self.calculate_checksum(base)
        else:
            last = ean[self.digits] if ean[self.digits:self.digits + 1].isdigit() else 0
        self.ean = f"{base}{last}"
        self.guardbar = guardbar

    def __str__(self):
        return self.ean

    def calculate_checksum(self, value=None):
        data = (value or self.ean[:self.digits]).encode()
        n = _ean_checksum(data, len(data), self._from_left)
        if n < 0:
            raise ValueError("only digits have a checksum")
        return n

    def get_fullcode(self):
        if self.guardbar:
            return f"{self.ean[0]} {self.ean[1:7]} {self.ean[7:]} >"
        return self.ean

    def build(self):
        return [_ean(self.ean.encode(), self._short, bool(self.guardbar)).decode()]

    def to_ascii(self):
        return self.build()[0].replace("G", "|").replace("1", "|").replace("0", " ")


class EuropeanArticleNumber13WithGuard(EuropeanArticleNumber13):
    name = "EAN-13 with guards"

    def __init__(self, ean, writer=None, no_checksum=False, guardbar=True):
        super().__init__(ean, writer, no_checksum, guardbar)


class JapanArticleNumber(EuropeanArticleNumber13):
    name = "JAN"

    def __init__(self, jan, *args, **kwargs):
        country = int(jan[:3])
        if not (450 <= country < 460 or 490 <= country < 500):
            raise WrongCountryCodeError("Country code isn't between 450-460 or 490-500.")
        super().__init__(jan, *args, **kwargs)


class EuropeanArticleNumber8(EuropeanArticleNumber13):
    name = "EAN-8"
    digits = 7
    _short = True

    def get_fullcode(self):
        if self.guardbar:
            return f"< {self.ean[:4]} {self.ean[4:]} >"
        return self.ean


class EuropeanArticleNumber8WithGuard(EuropeanArticleNumber8):
    name = "EAN-8 with guards"

    def __init__(self, ean, writer=None, no_checksum=False, guardbar=True):
        super().__init__(ean, writer, no_checksum, guardbar)


class EuropeanArticleNumber14(EuropeanArticleNumber13):
    name = "EAN-14"
    digits = 13
    _from_left = True


class Code39(_Barcode):
    name = "Code 39"

    def __init__(self, code, writer=None, add_checksum=True):
        self._no_writer(writer)
        self.code = code.upper()
        checksum = self.calculate_checksum()
        if add_checksum:
            self.code += checksum

    def __str__(self):
        return self.code

    def get_fullcode(self):
        return self.code

    def calculate_checksum(self):
        data = self.code.encode()
        n = _code39_checksum(data, len(data))
        if n < 0:
            raise IllegalCharacterError(f"{self.code!r} has characters that are not valid for Code 39")
        return chr(n)

    def build(self):
        return [_code39(self.code.encode()).decode()]


class Code128(_Barcode):
    name = "Code 128"
    _gs1 = False

    def __init__(self, code, writer=None):
        self._no_writer(writer)
        self.code = code
        self._charset = ord("C")
        try:
            data = code.encode("latin-1")
        except UnicodeEncodeError:
            data = b"\xff"
        if data and _allowed(data, len(data)) < 0:
            raise IllegalCharacterError(f"{code!r} has characters that are not valid for {self.name}")

    def __str__(self):
        return self.code

    def get_fullcode(self):
        return self.code

    def build(self):
        out = _code128(self.code.encode("latin-1"), self._charset, self._gs1)
        self._charset = out[0]  # the original starts the next build in the set where this one ended
        return [out[1:].decode()]


class Gs1_128(Code128):
    name = "GS1-128"
    FNC1_CHAR = "\xf1"
    _gs1 = True

    def __init__(self, code, writer=None):
        super().__init__(self.FNC1_CHAR + code, writer)

    def get_fullcode(self):
        return self.code[1:]


EAN13, EAN13_GUARD, EAN14, JAN = (EuropeanArticleNumber13, EuropeanArticleNumber13WithGuard, EuropeanArticleNumber14,
                                  JapanArticleNumber)
EAN8, EAN8_GUARD = EuropeanArticleNumber8, EuropeanArticleNumber8WithGuard
