"""varint in Blood: `encode` and `decode_bytes`."""
import mor_ffi

_lib = mor_ffi.Library("varint")
_pack = _lib.scalar("varint_pack", "u64", "u64")
_encode = _lib.bytes_out("varint_encode", "[u8]")
_decode_small = _lib.scalar("varint_decode_small", "[u8]")
_decode = _lib.bytes_out("varint_decode", "[u8]")


def encode(number):
    if not isinstance(number, int):
        raise TypeError("the number must be an integer")
    if number < 0:
        raise ValueError("negative numbers have no varint")
    if number < 0x100000000000000:
        packed = _pack(number)
        return packed.to_bytes((packed.bit_length() + 7) // 8 or 1, "little")
    return _encode(number.to_bytes((number.bit_length() + 7) // 8, "little"))


def decode_bytes(buf):
    if not isinstance(buf, bytes):
        if isinstance(buf, (str, int)):
            raise TypeError("a bytes-like object is required")
        buf = bytes(buf)
    number = _decode_small(buf, len(buf))
    if number >= 0:
        return number
    if number == -1:
        raise ValueError("the bytes end before the number does")
    return int.from_bytes(_decode(buf), "little")
