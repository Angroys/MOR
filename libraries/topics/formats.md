# File formats and parsing: 20 Python libraries in Blood

Ports for JSON5, TOML, patches, versions and more. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [braceexpand-blood](../../../../../braceexpand-blood) | Brace expansion as in Bash, such as `{1..3}` or `{a,b}` | Expand 240 host names | 1.09 | 0.0617 | 2.7 to 18 times faster |
| [diff-match-patch-blood](../../../../../diff-match-patch-blood) | Finding the differences between two texts, character by character | Compare two texts of 6,752 characters | 14.5 | 0.864 | from 15 times slower to 17 times faster |
| [filetype-blood](../../../../../filetype-blood) | The type of a file from its first bytes | Types of 7 different files | 0.134 | 0.0107 | 1.2 to 20 times faster |
| [hexdump-blood](../../../../../hexdump-blood) | Hex dumps with addresses and text, and back to bytes | Dump 16 KB | 4.99 | 0.0815 | 4.4 to 61 times faster |
| [humanfriendly-blood](../../../../../humanfriendly-blood) | File sizes, lengths and time spans that people can read and type | Format 500 sizes | 2.51 | 1.83 | 1.4 to 3.0 times faster |
| [humanize-blood](../../../../../humanize-blood) | Numbers that people can read, such as `1.2 million` | naturalsize of 500 sizes | 1.46 | 1.61 | from 1.5 times slower to about the same |
| [intelhex-blood](../../../../../intelhex-blood) | Intel HEX files for microcontrollers | Turn a HEX file of 64 KB into bytes | 24.3 | 1.02 | 2.3 to 111 times faster |
| [jsmin-blood](../../../../../jsmin-blood) | Making JavaScript files smaller | Minify a 32 KB script | 5.68 | 0.145 | 2.8 to 39 times faster |
| [json5-blood](../../../../../json5-blood) | Reading JSON5, which is JSON with comments, names without quotes and trailing commas | Read a settings file of 331 characters | 5.51 | 0.014 | 47 to 713 times faster |
| [logfmt-blood](../../../../../logfmt-blood) | Log lines of key=value pairs, read and written | Parse 1,000 request log lines | 35.8 | 1.6 | 5.8 to 22 times faster |
| [markupsafe-blood](../../../../../markupsafe-blood) (compiled) | Escaping text for HTML | Escape a 12 KB page | 0.0473 | 0.0821 | from 3.0 times slower to 12 times faster |
| [packaging-blood](../../../../../packaging-blood) | Python package versions and names | Parse and sort 1,000 mixed versions | 7.27 | 4.55 | from 6.2 times slower to 1.6 times faster |
| [pathspec-blood](../../../../../pathspec-blood) | Matching paths with .gitignore patterns | Match 2,000 paths with 19 lines | 11.1 | 2.77 | from 1.8 times slower to 11 times faster |
| [python-mimeparse-blood](../../../../../python-mimeparse-blood) | HTTP Accept headers and the best media type for them | Best of 3 types for a browser's Accept header | 0.0313 | 0.00684 | 1.1 to 4.6 times faster |
| [semver-blood](../../../../../semver-blood) | Semantic version numbers | Parse and sort 1,000 tags | 22.9 | 11.4 | 1.4 to 3.5 times faster |
| [srt-blood](../../../../../srt-blood) | SRT subtitles: read, sort and write | Read 1,000 subtitles | 9.18 | 1.7 | 1.7 to 5.4 times faster |
| [toml-blood](../../../../../toml-blood) | Reading TOML files | Read a project file of 39 lines | 0.521 | 0.0873 | 1.7 to 13 times faster |
| [unidiff-blood](../../../../../unidiff-blood) | Reading unified diffs, such as the output of `git diff` | Read a diff of 4,705 lines | 11.2 | 5.58 | 1.8 to 3.4 times faster |
| [uritemplate-blood](../../../../../uritemplate-blood) | URI templates of RFC 6570, filled with values | Fill 4 templates of a web API | 0.175 | 0.0207 | 4.4 to 8.4 times faster |
| [xmltodict-blood](../../../../../xmltodict-blood) (compiled) | XML as Python dictionaries | A catalogue with 500 books | 9.54 | 2.43 | from about the same to 3.9 times faster |

"Compiled" means that the original already uses compiled code.
