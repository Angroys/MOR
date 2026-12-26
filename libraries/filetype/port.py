"""filetype in Blood: `guess` and the other functions that tell the type of a file from its first bytes."""
import pathlib

import mor_ffi

_lib = mor_ffi.Library("filetype")
_guess = _lib.function("filetype_guess", "[u8] u64 u64")
_SIZE = 8192

# The types in the order of filetype (MIT): MIME type and extension.
_GROUPS = {
    "IMAGE": """image/vnd.dwg dwg image/x-xcf xcf image/jpeg jpg image/jpx jpx image/apng apng image/png png image/gif gif
        image/webp webp image/tiff tif image/x-canon-cr2 cr2 image/bmp bmp image/vnd.ms-photo jxr image/vnd.adobe.photoshop psd
        image/x-icon ico image/heic heic application/dicom dcm image/avif avif""",
    "AUDIO": """audio/aac aac audio/midi midi audio/mpeg mp3 audio/mp4 m4a audio/ogg ogg audio/x-flac flac audio/x-wav wav
        audio/amr amr audio/x-aiff aiff""",
    "VIDEO": """video/3gpp 3gp video/mp4 mp4 video/x-m4v m4v video/x-matroska mkv video/quicktime mov video/x-msvideo avi
        video/x-ms-wmv wmv video/mpeg mpg video/webm webm video/x-flv flv""",
    "FONT": "application/font-woff woff application/font-woff woff2 application/font-sfnt ttf application/font-sfnt otf",
    "DOCUMENT": """application/msword doc application/vnd.openxmlformats-officedocument.wordprocessingml.document docx
        application/vnd.oasis.opendocument.text odt application/vnd.ms-excel xls
        application/vnd.openxmlformats-officedocument.spreadsheetml.sheet xlsx application/vnd.oasis.opendocument.spreadsheet ods
        application/vnd.ms-powerpoint ppt application/vnd.openxmlformats-officedocument.presentationml.presentation pptx
        application/vnd.oasis.opendocument.presentation odp""",
    "ARCHIVE": """application/x-brotli br application/x-rpm rpm application/dicom dcm application/epub+zip epub
        application/zip zip application/x-tar tar application/x-rar-compressed rar application/gzip gz application/x-bzip2 bz2
        application/x-7z-compressed 7z application/pdf pdf application/x-msdownload exe application/x-shockwave-flash swf
        application/rtf rtf application/x-nintendo-nes-rom nes application/x-google-chrome-extension crx
        application/vnd.ms-cab-compressed cab application/octet-stream eot application/postscript ps application/x-xz xz
        application/x-sqlite3 sqlite application/x-deb deb application/x-unix-archive ar application/x-compress Z
        application/x-lzop lzo application/x-lzip lz application/x-executable elf application/x-lz4 lz4 application/zstd zst""",
    "APPLICATION": "application/wasm wasm",
}


class Type:
    __slots__ = ("mime", "extension", "_place")

    def __init__(self, mime, extension, place):
        self.mime, self.extension, self._place = mime, extension, place

    def is_extension(self, extension):
        return self.extension is extension

    def is_mime(self, mime):
        return self.mime is mime

    def match(self, buf):
        return _search(get_bytes(buf), self._place, self._place + 1) is not None


TYPES = []
_RANGES = {}
for _name, _text in _GROUPS.items():
    _words, _first = _text.split(), len(TYPES)
    TYPES += [Type(m, e, _first + i) for i, (m, e) in enumerate(zip(_words[::2], _words[1::2]))]
    _RANGES[_name] = _first, len(TYPES)
types = TYPES
_COUNT = len(TYPES)
_KINDS = [None, *TYPES, None]


def _search(data, first, last):
    found = _guess(data, len(data), first, last)
    if found <= 0:
        if found:
            raise mor_ffi.Unsupported("more than 900 Zstandard frames")
        _lib.check()
    return _KINDS[found]


def get_bytes(obj):
    if isinstance(obj, bytes):
        return obj if len(obj) <= _SIZE else obj[:_SIZE]
    if isinstance(obj, bytearray):
        return bytes(obj[:_SIZE])
    if isinstance(obj, (str, pathlib.PurePath)):
        with open(obj, "rb") as f:
            return f.read(_SIZE)
    if isinstance(obj, memoryview):
        return bytes(obj[:_SIZE].tolist())
    if hasattr(obj, "read"):
        if hasattr(obj, "tell") and hasattr(obj, "seek"):
            start = obj.tell()
            obj.seek(0)
            data = obj.read(_SIZE)
            obj.seek(start)
            return get_bytes(data)
        return get_bytes(obj.read(_SIZE))
    raise TypeError("Unsupported type as file input: %s" % type(obj))


def match(obj):
    return _search(get_bytes(obj), 0, _COUNT)


def guess(obj):
    return _search(get_bytes(obj), 0, _COUNT) if obj else None


def guess_mime(obj):
    kind = guess(obj)
    return kind.mime if kind else kind


def guess_extension(obj):
    kind = guess(obj)
    return kind.extension if kind else kind


def get_type(mime=None, ext=None):
    for kind in TYPES:
        if kind.extension == ext or kind.mime == mime:
            return kind
    return None


def _group(name):
    first, last = _RANGES[name]
    return lambda obj: _search(get_bytes(obj), first, last)


image_match = _group("IMAGE")
audio_match = _group("AUDIO")
video_match = _group("VIDEO")
font_match = _group("FONT")
document_match = _group("DOCUMENT")
archive_match = _group("ARCHIVE")
application_match = _group("APPLICATION")


def is_image(obj):
    return image_match(obj) is not None


def is_audio(obj):
    return audio_match(obj) is not None


def is_video(obj):
    return video_match(obj) is not None


def is_font(obj):
    return font_match(obj) is not None


def is_document(obj):
    return document_match(obj) is not None


def is_archive(obj):
    return archive_match(obj) is not None


def is_extension_supported(ext):
    return any(kind.extension == ext for kind in TYPES)


def is_mime_supported(mime):
    return any(kind.mime == mime for kind in TYPES)
