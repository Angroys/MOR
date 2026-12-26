"""xmltodict in Blood: `parse`."""
import json
import re

import mor_ffi

_lib = mor_ffi.Library("xmltodict")
_parse = _lib.bytes_out("xmltodict_parse", "[u8] bool bool [u8] [u8]", lambda n: n + n // 2 + 64)
_HEAD = re.compile(rb"""<\?xml[ \t\r\n]+version[ \t\r\n]*=[ \t\r\n]*(?:"1\.0"|'1\.0')"""
                   rb"""(?:[ \t\r\n]+encoding[ \t\r\n]*=[ \t\r\n]*(?:"([A-Za-z][-\w.]*)"|'([A-Za-z][-\w.]*)'))?"""
                   rb"""(?:[ \t\r\n]+standalone[ \t\r\n]*=[ \t\r\n]*(?:"(?:yes|no)"|'(?:yes|no)'))?[ \t\r\n]*\?>""")


class ExpatError(ValueError):
    """The XML is not well-formed."""


def parse(xml_input, encoding=None, *, xml_attribs=True, attr_prefix="@", cdata_key="#text", strip_whitespace=True, **options):
    if options:
        raise mor_ffi.Unsupported(f"not covered: {', '.join(options)}")
    if encoding not in (None, "utf-8"):
        raise mor_ffi.Unsupported("only UTF-8 is covered")
    if isinstance(xml_input, str):
        data, encoding = xml_input.encode(), "utf-8"
    elif isinstance(xml_input, bytes):
        data = xml_input
        data.decode()
    else:
        raise mor_ffi.Unsupported("files and generators are not covered")
    if data[:3] == b"\xef\xbb\xbf" or b"\0" in data[:4]:
        raise mor_ffi.Unsupported("a byte order mark is not covered")
    if data[:5] == b"<?xml" and data[5:6].isspace():
        head = _HEAD.match(data)
        if not head:
            raise mor_ffi.Unsupported("this XML declaration is not covered")
        if encoding is None and (head[1] or head[2] or b"utf-8").lower() != b"utf-8":
            raise mor_ffi.Unsupported("only UTF-8 is covered")
    prefix, key = attr_prefix.encode(), cdata_key.encode()
    try:
        return json.loads(_parse(data, bool(xml_attribs), bool(strip_whitespace), prefix, len(prefix), key, len(key)))
    except mor_ffi.Unsupported:
        raise
    except ValueError:
        raise ExpatError("the XML is not well-formed") from None
