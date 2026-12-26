"""pixelmatch in Blood: `pixelmatch(img1, img2, width, height, output, ...)`."""
import mor_ffi

_lib = mor_ffi.Library("pixelmatch")
_compare = _lib.scalar("pixelmatch_compare", "[u8] [u8] u64 u64 mut[u8] f64 bool f64 u32 u32 bool bool", "u64")


def _data(img):
    if isinstance(img, bytes):
        return img
    try:
        return bytes(img)
    except ValueError:
        raise mor_ffi.Unsupported("image values must be whole numbers from 0 to 255") from None


def _color(rgb):
    r, g, b = rgb
    if not all(isinstance(c, int) and 0 <= c <= 255 for c in (r, g, b)):
        raise mor_ffi.Unsupported("colours must be whole numbers from 0 to 255")
    return r << 16 | g << 8 | b


def pixelmatch(img1, img2, width, height, output=None, threshold=0.1, includeAA=False, alpha=0.1,
               aa_color=(255, 255, 0), diff_color=(255, 0, 0), diff_mask=False, fail_fast=False):
    size = len(img1)
    if size != len(img2):
        raise ValueError("Image sizes do not match.", size, len(img2))
    if output and len(output) != size:
        raise ValueError("Diff image size does not match img1 & img2.", size, len(output))
    if size != width * height * 4:
        raise ValueError("Image data size does not match width/height.", size, width * height * 4)
    if not size:
        return 0
    if img1 == img2 and (not output or diff_mask):
        return 0
    if output and not 0 <= alpha <= 1:
        raise mor_ffi.Unsupported("alpha must be from 0 to 1")
    a, b = _data(img1), _data(img2)
    out = bytearray(_data(output)) if output else bytearray()
    buffer = (mor_ffi.ctypes.c_char * len(out)).from_buffer(out)
    n = _compare(a, size, b, size, width, height, buffer, len(out), threshold, bool(includeAA), alpha,
                 _color(aa_color), _color(diff_color), bool(diff_mask), bool(fail_fast))
    if output:
        output[:] = out
    return n
