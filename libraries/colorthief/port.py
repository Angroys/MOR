"""colorthief in Blood: `ColorThief(file).get_color()` and `.get_palette()`. Pillow opens the file, as in the original."""
import struct

from PIL import Image

import mor_ffi

_palette = mor_ffi.Library("colorthief").bytes_out("colorthief_palette", "[u8] i64 u64", grow=lambda n: 2048)


class ColorThief:
    def __init__(self, file):
        self.image = Image.open(file)

    def get_color(self, quality=10):
        return self.get_palette(5, quality)[0]

    def get_palette(self, color_count=10, quality=10):
        if not isinstance(color_count, int) or not isinstance(quality, int):
            raise TypeError("color_count and quality must be whole numbers")
        if quality < 1 or not 2 <= color_count <= 256:
            raise ValueError("quality must be 1 or more, and color_count from 2 to 256")
        out = _palette(self.image.convert("RGBA").tobytes(), color_count, quality)
        v = struct.unpack(f"<{len(out) // 2}H", out)
        return [v[i:i + 3] for i in range(0, len(v), 3)]
