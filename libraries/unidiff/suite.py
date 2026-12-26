import difflib
import random

import mor_ffi
import unidiff

port = mor_ffi.load("unidiff")

LIBRARY = {
    "topic": "formats",
    "purpose": "Reading unified diffs, such as the output of `git diff`",
    "license": "MIT",
    "url": "https://github.com/matiasb/python-unidiff",
    "covers": "`PatchSet` with its files, hunks and lines, their counts, modes and flags, and `str` to write the diff back",
    "limits": "Reads text, bytes or an open file, not a list of lines. Error messages give the line number instead of its text. "
              "Blood reads the diff, and most of the remaining time is Python that makes the `Line` objects.",
}


def show(module, text, metadata_only=False, **options):
    patch = module.PatchSet(text, metadata_only=metadata_only, **options)
    files = []
    for f in patch:
        hunks = [[h.source_start, h.source_length, h.target_start, h.target_length, h.section_header, h.added, h.removed, h.is_valid(),
                  repr(h), [[l.value, l.line_type, l.source_line_no, l.target_line_no, l.diff_line_no] for l in h]] for h in f]
        files.append([f.path, f.source_file, f.target_file, f.source_timestamp, f.target_timestamp, f.is_binary_file, f.source_mode,
                      f.target_mode, f.diff_line_no, None if f.patch_info is None else list(f.patch_info), f.is_rename, f.is_added_file,
                      f.is_removed_file, f.is_modified_file, f.is_symlink, f.is_submodule, f.added, f.removed, hunks])
    return [files, str(patch), repr(patch), patch.added, patch.removed, len(patch.added_files), len(patch.removed_files)]


GIT = """diff --git a/old name.txt b/new name.txt
similarity index 90%
rename from old name.txt
rename to new name.txt
index 1234abc..5678def 100644
--- a/old name.txt
+++ b/new name.txt
@@ -1,3 +1,3 @@ def f():
 one
-two
+Two é
 three
\\ No newline at end of file
diff --git a/run.sh b/run.sh
old mode 100644
new mode 100755
diff --git a/link b/link
new file mode 120000
index 0000000..1de5659
--- /dev/null
+++ b/link
@@ -0,0 +1 @@
+target
\\ No newline at end of file
diff --git a/gone b/gone
deleted file mode 100644
index 1de5659..0000000
--- a/gone
+++ /dev/null
@@ -1 +0,0 @@
-target
diff --git a/x.png b/x.png
index 1de5659..2222222 100644
Binary files a/x.png and b/x.png differ
"""

LINES = ["diff --git a/x b/x\n", "diff --git a/x y b/z b/w\n", 'diff --git "a/x" "b/y"\n', "diff --git x y z\n", "diff --git x\n",
         "diff --git svn://a/b svn://c/d e\n", "diff --git a/x\tb/x\n", "new file mode 100644\n", "new file mode 12x\n",
         "deleted file mode 100644\n", "old mode 100644\n", "new mode 100755\n", "index 12ab..34cd 100644\n", "index 12ab..34cd\n",
         "--- a/x\n", "+++ b/x\n", "--- a/x\t2024-01-01 10:00\n", "+++ b/x\t2024-01-02\n", "--- /dev/null\n", "+++ /dev/null\n", "--- \n",
         "+++ \n", "--- a\t\n", "@@ -1 +1 @@\n", "@@ -1,2 +1,2 @@ f\n", "@@ -0,0 +1 @@\n", "@@ -1 +0,0 @@g\n", "@@ -0,0 +0,0 @@\n",
         "@@ -a +1 @@\n", " c\n", "-r\n", "+a\n", "\n", "\r\n", "\\ No newline at end of file\n", "Binary files a/x and b/x differ\n",
         "Binary file x has changed\n", "Binary files a\t2024-01-01 and b\t2024-01-02 differ\n", "Binary files and and b differ\n",
         "Binary files a and b and c differ\n", "GIT binary patch\n", "Index: x\n", "=====\n", "text é\n", "\r", "-", "+++"]


def made(rng, files, lines):
    text = []
    for k in range(files):
        a = [f"{rng.choice(['x = ', 'return ', 'é ', 'if '])}{rng.randrange(1000)}\n" for _ in range(lines)]
        b = [line if rng.random() < 0.9 else rng.choice(["", "new\n", line + "more\n"]) for line in a]
        name = f"src/file{k}.py"
        text.append(f"diff --git a/{name} b/{name}\nindex 12ab..34cd 100644\n")
        text += difflib.unified_diff(a, "".join(b).splitlines(True), "a/" + name, "b/" + name)
    return "".join(text)


def cases():
    rng = random.Random(17)
    texts = ["", "\n", "hello", GIT, GIT.replace("\n", "\r\n"), GIT.encode(), GIT[:300], GIT[:-1], "@@ -1 +1 @@\n-a\n+b\n",
             "--- a\n+++ b\n@@ -1 +1 @@\n-a\r\n+b\r\n", "--- a\n+++ b\n@@ -1,3 +1,3 @@\n a\n\n c\n", "--- a\n+++ b\n@@ -1,2 +1,2 @@\n a\n\r\r\n",
             "--- a\n+++ b\n@@ -1 +1 @@\n*a\n", "--- a\n+++ b\n@@ -٣ +1 @@\n", b"\xff", "--- a\n+++ b\n@@ -1,99999999999999999999 +1 @@\n",
             "--- a\n+++ b\n@@ -1 +1 @@\n-a\n+b\n\n\n--- c\n+++ d\n@@ -0,0 +1 @@\n+b\n", "\ud800"]
    texts += ["".join(rng.choice(LINES) for _ in range(rng.randrange(1, 9))) for _ in range(4000)]
    for _ in range(3000):  # mostly valid files with one or two odd lines
        some = []
        for _ in range(rng.randrange(1, 4)):
            some += rng.choice([["--- a/x\n", "+++ b/x\n"], ["diff --git a/x b/x\n"], ["diff --git a/x b/x\n", "--- a/x\n", "+++ b/x\n"]])
            some += rng.choice([[], ["@@ -1 +1 @@\n", "-r\n", "+a\n"], ["@@ -1,2 +1,2 @@ f\n", " c\n", "-r\n", "+a\n"], ["@@ -0,0 +1 @@\n", "+a\n"]])
        for _ in range(rng.randrange(3)):
            some.insert(rng.randrange(len(some) + 1), rng.choice(LINES))
        texts.append("".join(some))
    texts += [made(rng, rng.randrange(1, 4), rng.randrange(1, 60)) for _ in range(100)]
    for text in texts:
        for only in (False, True):
            yield f"{text[:200]!r} {only}", lambda: show(unidiff, text, only), lambda: show(port, text, only)
    yield "latin-1", lambda: show(unidiff, GIT.encode("latin-1"), encoding="latin-1"), lambda: show(port, GIT.encode("latin-1"), encoding="latin-1")
    yield "a list", lambda: show(unidiff, GIT.splitlines(True)), lambda: show(port, GIT.splitlines(True))


def benches():
    rng = random.Random(18)
    text, small = made(rng, 20, 400), made(rng, 1, 12)
    yield f"Read a diff of {len(text.splitlines()):,} lines", lambda: len(unidiff.PatchSet(text)), lambda: len(port.PatchSet(text))
    yield ("The same with `metadata_only`", lambda: len(unidiff.PatchSet(text, metadata_only=True)),
           lambda: len(port.PatchSet(text, metadata_only=True)))
    yield f"Read a diff of {len(small.splitlines())} lines", lambda: len(unidiff.PatchSet(small)), lambda: len(port.PatchSet(small))
