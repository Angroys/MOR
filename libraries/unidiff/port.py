"""unidiff in Blood: `PatchSet` with its files, hunks and lines."""
import json
import re

import mor_ffi

_lib = mor_ffi.Library("unidiff")
_parse = _lib.function("unidiff_parse", "[u8] bool mut[u8]")
_PREFIX = re.compile(r"^[abciow12]/")
_NULL = "/dev/null"
_ERRORS = {1: "Hunk diff line expected", 2: "Hunk is longer than expected", 3: "Hunk is shorter than expected",
           4: "Unexpected file mode", 5: "Target without source", 6: "Unexpected hunk found", 7: "Unexpected marker",
           8: "Unexpected binary patch marker"}


class UnidiffParseError(Exception):
    pass


class Line:
    __slots__ = ("value", "line_type", "source_line_no", "target_line_no", "diff_line_no")

    def __init__(self, value, line_type, source_line_no=None, target_line_no=None, diff_line_no=None):
        self.value = value
        self.line_type = line_type
        self.source_line_no = source_line_no
        self.target_line_no = target_line_no
        self.diff_line_no = diff_line_no

    def __repr__(self):
        return "<Line: %s%s>" % (self.line_type, self.value)

    def __str__(self):
        return self.line_type + self.value

    def __eq__(self, other):
        if not isinstance(other, Line):
            return NotImplemented
        return all(getattr(self, k) == getattr(other, k) for k in Line.__slots__)

    is_added = property(lambda self: self.line_type == "+")
    is_removed = property(lambda self: self.line_type == "-")
    is_context = property(lambda self: self.line_type == " ")


class PatchInfo(list):
    def __repr__(self):
        return "<PatchInfo: %s>" % self[0].strip()

    def __str__(self):
        return "".join(self)


class Hunk(list):
    def __init__(self, src_start=0, src_len=0, tgt_start=0, tgt_len=0, section_header=""):
        super().__init__()
        self.source_start = int(src_start)
        self.source_length = 1 if src_len is None else int(src_len)
        self.target_start = int(tgt_start)
        self.target_length = 1 if tgt_len is None else int(tgt_len)
        self.section_header = section_header
        self._added = self._removed = None

    def __repr__(self):
        return "<Hunk: @@ %d,%d %d,%d @@ %s>" % (self.source_start, self.source_length, self.target_start,
                                                 self.target_length, self.section_header)

    def __str__(self):
        head = "@@ -%d,%d +%d,%d @@%s\n" % (self.source_start, self.source_length, self.target_start, self.target_length,
                                            " " + self.section_header if self.section_header else "")
        return head + "".join(map(str, self))

    @property
    def added(self):
        return sum(line.is_added for line in self) if self._added is None else self._added

    @property
    def removed(self):
        return sum(line.is_removed for line in self) if self._removed is None else self._removed

    def source_lines(self):
        return (line for line in self if line.is_context or line.is_removed)

    def target_lines(self):
        return (line for line in self if line.is_context or line.is_added)

    source = property(lambda self: [str(line) for line in self.source_lines()])
    target = property(lambda self: [str(line) for line in self.target_lines()])

    def is_valid(self):
        return len(self.source) == self.source_length and len(self.target) == self.target_length


class PatchedFile(list):
    def __init__(self, patch_info=None, source="", target="", source_timestamp=None, target_timestamp=None, is_binary_file=False,
                 source_mode=None, target_mode=None, diff_line_no=None):
        super().__init__()
        self.patch_info = patch_info
        self.source_file = source
        self.target_file = target
        self.source_timestamp = source_timestamp
        self.target_timestamp = target_timestamp
        self.is_binary_file = is_binary_file
        self.source_mode = source_mode
        self.target_mode = target_mode
        self.diff_line_no = diff_line_no

    def __repr__(self):
        return "<PatchedFile: %s>" % self.path

    def __str__(self):
        text = "" if self.patch_info is None else str(self.patch_info)
        if not self.is_binary_file and self:
            for mark, name, time in (("---", self.source_file, self.source_timestamp), ("+++", self.target_file, self.target_timestamp)):
                text += "%s %s%s\n" % (mark, name, "\t" + time if time else "")
        return text + "".join(map(str, self))

    @property
    def path(self):
        name = self.source_file
        if name in (None, _NULL) or (self.is_rename and self.target_file not in (None, _NULL)):
            name = self.target_file
        quoted = name.startswith('"') and name.endswith('"')
        if quoted:
            name = name[1:-1]
        if _PREFIX.match(name):
            name = name[2:]
        return f'"{name}"' if quoted else name

    added = property(lambda self: sum(h.added for h in self))
    removed = property(lambda self: sum(h.removed for h in self))

    @property
    def is_rename(self):
        return self.source_file != _NULL and self.target_file != _NULL and self.source_file[2:] != self.target_file[2:]

    @property
    def is_added_file(self):
        return self.source_file == _NULL or (len(self) == 1 and self[0].source_start == 0 and self[0].source_length == 0)

    @property
    def is_removed_file(self):
        return self.target_file == _NULL or (len(self) == 1 and self[0].target_start == 0 and self[0].target_length == 0)

    is_modified_file = property(lambda self: not (self.is_added_file or self.is_removed_file))
    _file_mode = property(lambda self: self.source_mode if self.target_mode is None else self.target_mode)
    is_symlink = property(lambda self: self._file_mode == "120000")
    is_submodule = property(lambda self: self._file_mode == "160000")


class PatchSet(list):
    """The files of a unified diff, given as text, bytes or an open file."""

    def __init__(self, f, encoding=None, metadata_only=False):
        super().__init__()
        if hasattr(f, "read"):
            f = f.read()
            if isinstance(f, bytes) and encoding is None:
                raise TypeError("bytes need an encoding")
        if isinstance(f, bytes):
            f = f.decode(encoding or "UTF-8")
        if not isinstance(f, str):
            raise mor_ffi.Unsupported("a list of lines")
        try:
            data = f.encode()
        except UnicodeEncodeError:
            raise mor_ffi.Unsupported("lone surrogates") from None
        for *head, info, hunks in _read(data, not metadata_only):
            source, target, source_time, target_time, binary, source_mode, target_mode, number = head
            file = PatchedFile(None if info is None else PatchInfo(info), source, target, source_time, target_time, binary,
                               source_mode, target_mode, number)
            for *numbers, added, removed, lines in hunks:
                hunk = Hunk(*numbers)
                hunk.extend([Line(*line) for line in lines])
                if metadata_only:
                    hunk._added, hunk._removed = added, removed
                file.append(hunk)
            self.append(file)

    @classmethod
    def from_filename(cls, filename, encoding="UTF-8", errors=None, newline=None, metadata_only=False):
        if newline not in (None, "\n"):
            raise mor_ffi.Unsupported("other line breaks")
        with open(filename, encoding=encoding, errors=errors, newline=newline) as f:
            return cls(f, metadata_only=metadata_only)

    @classmethod
    def from_string(cls, data, encoding=None, errors="strict", metadata_only=False):
        if isinstance(data, bytes):
            data = data.decode(encoding or "UTF-8", errors)
        return cls(data, metadata_only=metadata_only)

    def __repr__(self):
        return "<PatchSet: %s>" % super().__repr__()

    def __str__(self):
        return "".join(map(str, self))

    added_files = property(lambda self: [f for f in self if f.is_added_file])
    removed_files = property(lambda self: [f for f in self if f.is_removed_file])
    modified_files = property(lambda self: [f for f in self if f.is_modified_file])
    added = property(lambda self: sum(f.added for f in self))
    removed = property(lambda self: sum(f.removed for f in self))


def _read(data, keep):
    size = len(data) * 3 + 4096
    while True:
        out = (mor_ffi.ctypes.c_char * size)()
        n = _parse(data, len(data), keep, out, size)
        if n == 0:
            _lib.check()
        if n == -2:
            raise mor_ffi.Unsupported("numbers that are not plain ASCII digits, or are very large")
        if n < 0:
            raise UnidiffParseError(f"{_ERRORS[-n % 16]}: line {-n // 16}")
        if n <= size:
            return json.loads(out[:n])
        size = n
