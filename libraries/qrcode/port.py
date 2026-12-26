"""qrcode in Blood: the class `QRCode` with `add_data`, `make`, `best_fit` and `get_matrix`."""
import array
from itertools import accumulate

import mor_ffi

ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H = 1, 0, 3, 2

_lib = mor_ffi.Library("qrcode")
_make = _lib.scalar("qrcode_make", "[u8] [u64] [u64] u64 bool u64 u64 mut[u8]")


class DataOverflowError(Exception):
    pass


class QRCode:
    def __init__(self, version=None, error_correction=ERROR_CORRECT_M, box_size=10, border=4, image_factory=None,
                 mask_pattern=None):
        if int(box_size) <= 0:
            raise ValueError(f"Invalid box size (was {box_size}, expected larger than 0)")
        if int(border) < 0:
            raise ValueError(f"Invalid border value (was {border}, expected 0 or larger than that)")
        if image_factory is not None:
            raise mor_ffi.Unsupported("images are not covered, only the matrix")
        self._version = self._requested = self._mask = None
        self.version = version
        self.error_correction = int(error_correction)
        self.box_size = int(box_size)
        self.border = int(border)
        self.mask_pattern = mask_pattern
        self.clear()

    def clear(self):
        self.modules, self.modules_count = [[]], 0
        self._made, self._data = False, []
        self._version = self._requested

    @property
    def version(self):
        if self._version is None:
            self.best_fit()
        return self._version

    @version.setter
    def version(self, value):
        if value is not None:
            value = int(value)
            if not 1 <= value <= 40:
                raise ValueError(f"Invalid version (was {value}, expected 1 to 40)")
        self._requested = value
        self._set_version(value)

    def _set_version(self, value):
        if value != self._version:
            self._made = False
        self._version = value

    @property
    def mask_pattern(self):
        return self._mask

    @mask_pattern.setter
    def mask_pattern(self, pattern):
        if pattern is not None:
            if not isinstance(pattern, int):
                raise TypeError(f"Invalid mask pattern (was {type(pattern)}, expected int)")
            if not 0 <= pattern <= 7:
                raise ValueError(f"Mask pattern should be in range(8) (got {pattern})")
        if pattern != self._mask:
            self._made = False
        self._mask = pattern

    def add_data(self, data, optimize=20):
        if type(data).__name__ == "QRData":
            raise mor_ffi.Unsupported("QRData objects are not covered")
        if optimize and (not isinstance(optimize, int) or optimize < 0):
            raise mor_ffi.Unsupported("optimize must be a whole number of 0 or more")
        self._data.append((data if isinstance(data, bytes) else str(data).encode("utf-8"), int(optimize or 0)))
        self._made = False

    def _call(self, version, fit, out):
        if not 0 <= self.error_correction <= 3:
            raise ValueError(f"bad error correction level: {self.error_correction}")
        data = b"".join(d for d, _ in self._data)
        ends = array.array("Q", accumulate(len(d) for d, _ in self._data))
        minimums = array.array("Q", (m for _, m in self._data))
        n = _make(data, len(data), *mor_ffi.view(ends), *mor_ffi.view(minimums), version or 0, fit,
                  self.error_correction, 8 if self._mask is None else int(self._mask), out, len(out))
        if n < 0:
            raise DataOverflowError("Data too large for a QR code at this version and error correction level.")
        return n

    def best_fit(self, start=None):
        start = 1 if start is None else start
        if not 1 <= start <= 40:
            raise ValueError(f"Invalid version (was {start}, expected 1 to 40)")
        self._set_version(self._call(start, True, b""))
        return self._version

    def make(self, fit=True):
        out = mor_ffi.ctypes.create_string_buffer(177 * 177)
        self._set_version(self._call(self._version, bool(fit), out))
        n = self.modules_count = self._version * 4 + 17
        self.modules = memoryview(out)[:n * n].cast("B").cast("?", (n, n)).tolist()
        self._made = True

    def get_matrix(self):
        if not self._made:
            self.make()
        if not self.border:
            return self.modules
        side = [False] * self.border
        width = self.modules_count + 2 * self.border
        return ([[False] * width for _ in side] + [side + row + side for row in self.modules]
                + [[False] * width for _ in side])

    def _not_covered(self, *args, **kwargs):
        raise mor_ffi.Unsupported("images and text output are not covered, only the matrix")

    make_image = print_ascii = print_tty = get_ascii = _not_covered
