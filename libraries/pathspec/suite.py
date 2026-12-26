import pathlib
import random

import mor_ffi
import pathspec

port = mor_ffi.load("pathspec")

LIBRARY = {
    "topic": "formats",
    "purpose": "Matching paths with .gitignore patterns",
    "license": "MPL-2.0",
    "url": "https://github.com/cpburnz/python-pathspec",
    "covers": "`GitIgnoreSpec.from_lines`, `match_file` and `match_files`",
    "limits": "Only gitignore patterns with Git's own behavior, not the basic `PathSpec`, and no walking of folders. "
              "`match_files` checks all paths at once and is much faster than `match_file` in a loop, which reads the patterns "
              "again on each call. The original was measured with its standard backend, without `re2` or `hyperscan`. "
              "Paths with a line break are refused.",
}

IGNORE = """# Python
__pycache__/
*.py[cod]
*$py.class
.Python
build/
develop-eggs/
dist/
/lib/
*.egg-info/
!keep/*.pyc
.env*
docs/_build/
target/
**/node_modules/**
src/**/generated/*.c
*.log
!important.log
.idea
*.sw?
""".split("\n")


def match(module, lines, names):
    spec = module.GitIgnoreSpec.from_lines(lines)
    return [list(spec.match_files(names)), list(spec.match_files(names, negate=True)), [spec.match_file(n) for n in names[:8]]]


def cases():
    rng = random.Random(15)
    names = ["a", "b", "ab", "a/b", "a/b/c", "b/a", "a.c", "a/a.c", "a/b.c/a", "x/a/b/c", "a b", "a ", "#a", "!a", "[a", "a]", "é", "a/é/b", "*",
             "a\\b", "ab/c/ab", "a//b", "/a", "./a", "/", "", "a/", "-", "a-c", "^", "A", "日本/a", "a.c/a.c", "c/b/a/b", "\u3000", "b/", "a/b/"]
    fixed = [[], [""], ["*"], ["**"], ["/"], ["*/"], ["**/"], ["/**"], ["/*"], ["**/*"], ["*/**"], ["**/**"], ["!"], ["!/"], ["//"], ["a//b"],
             ["a/**"], ["a/**/"], ["**/a"], ["**/a/"], ["a/**/b"], ["a/**/**/b"], ["a**b"], ["a/*"], ["a/*/c"], ["***"], ["\\"], ["a\\"],
             ["a\\ "], ["a "], ["a\\  "], [" a"], ["\\#a"], ["#a"], ["\\!a"], ["!a"], ["a", "!a"], ["a/", "!a/b"], ["a", "!a/b"], ["*", "!b"],
             ["*", "!a/", "!a/b"], ["[ab]"], ["[!a]"], ["[^a]"], ["[]a]"], ["[!]a]"], ["[]"], ["[!]"], ["[a-c]"], ["[c-a]"], ["[a-]"], ["[-a]"],
             ["[--a]"], ["[a"], ["[a/b]"], ["a[!x]b"], ["a[^x]b/"], ["[\\]a]"], ["[a\\]"], ["[^^]"], ["[*]"], ["[?]b"], ["?"], ["??"], ["a?b"],
             ["é"], ["[é-ê]"], ["a/?/b"], ["*.c"], ["*.c/"], ["a\r\n"], ["a\u3000"], ["\t"], ["[a]]"], ["[[a]"], ["*a*b*"], ["a/b/", "!*.c"],
             "ab", None, [b"a"], ["a\nb"]]
    for lines in fixed:
        yield f"{lines!r}", lambda: match(pathspec, lines, names), lambda: match(port, lines, names)
    tokens = ["a", "b", "c", "*", "**", "/", "/", "?", "[ab]", "[!a]", ".c", "\\", " ", "!", "é", "[", "]", "-"]
    for _ in range(1200):
        lines = ["".join(rng.choice(tokens) for _ in range(rng.randrange(1, 7))) for _ in range(rng.choice([1, 1, 1, 2, 3]))]
        some = ["".join(rng.choice(["a", "b", "c", "/", "/", ".c", "é", " ", "-", "]"]) for _ in range(rng.randrange(1, 9))) for _ in range(25)]
        yield f"{lines!r}", lambda: match(pathspec, lines, some), lambda: match(port, lines, some)
    files = tree(rng, 300)
    yield "a usual file", lambda: match(pathspec, IGNORE, files), lambda: match(port, IGNORE, files)
    yield "a line break", lambda: match(pathspec, ["a"], ["a\nb"]), lambda: match(port, ["a"], ["a\nb"])
    paths = [pathlib.PurePosixPath("a/b.log"), pathlib.PurePosixPath("c")]
    yield "path objects", lambda: match(pathspec, IGNORE, paths), lambda: match(port, IGNORE, paths)


def tree(rng, n):
    folders = ["src", "lib", "docs", "docs/_build", "tests", "keep", "node_modules", "app/core", "build", "generated", "pkg.egg-info"]
    files = ["main.py", "main.pyc", "a.log", "important.log", "README.md", "x.c", ".env.local", "b.swp", "index.js", "data.json"]
    return ["/".join(rng.choice(folders) for _ in range(rng.randrange(0, 4))).strip("/") + "/" + rng.choice(files) for _ in range(n)]


def benches():
    rng = random.Random(16)
    files, few = tree(rng, 2000), tree(rng, 1)
    a, b = pathspec.GitIgnoreSpec.from_lines(IGNORE), port.GitIgnoreSpec.from_lines(IGNORE)
    yield "Match 2,000 paths with 19 lines", lambda: list(a.match_files(files)), lambda: list(b.match_files(files))
    yield "Match one path with 19 lines", lambda: a.match_file(few[0]), lambda: b.match_file(few[0])
    yield ("Read the 19 lines", lambda: pathspec.GitIgnoreSpec.from_lines(IGNORE) is None,
           lambda: port.GitIgnoreSpec.from_lines(IGNORE) is None)
