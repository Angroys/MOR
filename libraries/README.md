# Python libraries in Blood

Popular Python libraries, rebuilt in [Blood](https://github.com/anomalyco/blood) so that they do the same with less time or
memory. 11 are complete enough to install. 129 smaller ports cover part
of their originals and can be built from this folder. 24 more are prototypes that are being completed.

[Back to Mac on Blood](../README.md) · [Ready to install](#ready-to-install) · [Ports with code](#ports-with-code) · [Prototypes](#prototypes) · [Ask for a library](../../../issues/new/choose)

## Ready to install

One `pip install` and your code stays the same: `import mistune` then uses the Blood version. `pip uninstall` brings the
original back. You need a Mac with Apple silicon and macOS 15 or later, but not Blood. Each repository has the install line
and says what is missing or different.

| Repository | Original | For | Original (ms) | Blood (ms) | Faster | Memory, original (MB) | Memory, Blood (MB) | Original's tests passed |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [unidecode-blood](../../../../unidecode-blood) | [Unidecode](https://github.com/avian2/unidecode) | Text to ASCII | 0.158 | 0.0055 | 29 times | 22 | 23 | 65 of 65 |
| [python-slugify-blood](../../../../python-slugify-blood) | [python-slugify](https://github.com/un33k/python-slugify) | Text for web addresses | 2.02 | 1.12 | 1.8 times | 27 | 24 | 140 of 141 |
| [html2text-blood](../../../../html2text-blood) | [html2text](https://github.com/Alir3z4/html2text) | HTML to Markdown | 10.3 | 0.253 | 41 times | 26 | 26 | 196 of 196 |
| [mistune-blood](../../../../mistune-blood) | [mistune](https://github.com/lepture/mistune) | Markdown to HTML | 17.6 | 0.239 | 74 times | 27 | 27 | 1,324 of 1,324 |
| [python-docx-blood](../../../../python-docx-blood) | [python-docx](https://github.com/python-openxml/python-docx) | Word files | 90.6 | 35 | 2.6 times | 101 | 64 | 1,506 of 1,510 |
| [jmespath-blood](../../../../jmespath-blood) | [jmespath](https://github.com/jmespath/jmespath.py) | Searching JSON | 2.83 | 0.154 | 18 times | 25 | 26 | All |
| [jsonpath-ng-blood](../../../../jsonpath-ng-blood) | [jsonpath-ng](https://github.com/jsonpath-ng/jsonpath-ng) | Searching JSON | 6.32 | 0.822 | 7.7 times | 32 | 26 | 1,598 of 1,602 |
| [phonenumbers-blood](../../../../phonenumbers-blood) | [phonenumbers](https://github.com/daviddrysdale/python-phonenumbers) | Phone numbers | 9.16 | 1.96 | 4.7 times | 28 | 27 | 320 of 320 |
| [croniter-blood](../../../../croniter-blood) | [croniter](https://github.com/pallets-eco/croniter) | Times of repeated jobs | 0.605 | 0.158 | 3.8 times | 31 | 26 | 313 of 313 |
| [jiwer-blood](../../../../jiwer-blood) | [JiWER](https://github.com/jitsi/jiwer) | Speech recognition errors | 12.5 | 0.775 | 16 times | 29 | 26 | 82 of 82 |
| [wcwidth-blood](../../../../wcwidth-blood) | [wcwidth](https://github.com/jquast/wcwidth) | Width of text in a terminal | 0.0218 | 0.0132 | 1.7 times | 48 | 26 | 2,028 of 2,035 |

- Each row is one mixed task with the same result in both versions: the fastest of at least 14 runs on an M4 Mac with
  Python 3.13. Memory is the peak of the whole Python process, of which Python itself is about 17 MB.
- Unidecode and jmespath save time but no memory here: both used 1 MB more.
- Some other tasks gain less, and a few are slower. Very short `wcwidth` calls are one example. The repositories list them.
- Tests were run on the installed package with the import unchanged. "Of" counts the tests that pass with the original and
  can be loaded here. The ones that fail look at internals of the original, except one in python-slugify, which
  is about letters that are new in Unicode.

## Ports with code

These smaller libraries have their Blood code, tests and benchmarks in this folder. You build them yourself. Each one
covers part of its original, and its page lists the limits. Where a port does not cover an input, it stops with an error
and does not guess.

<!-- ports:start, written by run.py report -->

| Topic | Ports | Faster in the main task | Same or slower |
| --- | ---: | ---: | --- |
| [Text](topics/text.md) | 19 | 17 | jellyfish, wcwidth |
| [Encoding, hashing and encryption](topics/encoding.md) | 20 | 17 | base36, cobs, varint |
| [File formats and parsing](topics/formats.md) | 20 | 18 | humanize, MarkupSafe |
| [Maps and geometry](topics/geo.md) | 10 | 7 | haversine, mercantile, pygeohash |
| [Dates and calendars](topics/dates.md) | 9 | 6 | convertdate, jdcal, timeago |
| [Graphics and color](topics/graphics.md) | 13 | 12 | noise |
| [Algorithms and games](topics/algorithms.md) | 17 | 14 | intervaltree, jenkspy, pymorton |
| [Science and signals](topics/science.md) | 14 | 13 | transforms3d |
| [Language processing](topics/nlp.md) | 7 | 7 | none |

129 ports, 445 tests in Blood and 554,446 cases equal to the original. In the main task 111 ports were faster than the original. Of all 431 measured tasks, 55 were slower.

<!-- ports:end -->

### Use a port

You need Blood 0.0.23, Clang 16 or later and Python 3.11 or later. From the main folder of this repository:

```sh
python3 libraries/run.py build base58
```

```python
import sys
sys.path.insert(0, "libraries")
import mor_ffi
base58 = mor_ffi.load("base58")
base58.b58encode(b"hello world")   # b'StV1DL6CwTryKyV'
```

A port has the same function names as its original, and does not need the original. Thirteen ports that work with arrays or
images need NumPy or Pillow: ahrs, colormath, colorthief, detecta, fastdtw, lttb, nolds, opensimplex, pymannkendall,
pyquaternion, runstats, similaritymeasures and transforms3d. The ports are not on PyPI yet.

### Test and measure them yourself

```sh
python3 -m venv target/venv && . target/venv/bin/activate
pip install -r libraries/requirements.txt   # the originals
python3 libraries/run.py all                # build, test, measure and write the pages
python3 libraries/run.py test toml chess    # or only some
```

### How the ports were measured

- The speed was measured on Linux x86-64 only. The tests also ran on a Mac with an M4 and macOS 27: all 129 ports build
  there, and 128 give the results of the original. The original of `noise` rounds differently on Apple silicon, which
  [its page](noise/README.md) explains.
- Both versions ran in the same Python process, in turns, with the same input. Their results were compared first.
- The tables show the median processor time of 11 rounds, because the computer was busy with other work. The Blood time
  includes the call from Python. Treat a difference under 10% as a tie.
- Every comparison was repeated with other random inputs, and the first 100 ports were measured twice.
- "Python" is the original as you install it. Some originals already use compiled code, and the tables mark them.
- Some gains come from a better method and not from the language. The limits on each page say where we know this.
- Ports that turned out slower stay in the list, so that nobody has to find out again. A very short call often loses,
  because the step from Python to Blood takes 1 to 3 microseconds.

### What is in each folder

`port.py` is the Python side, the `.blood` file has the port and its tests, `suite.py` compares it with the original and
times both, and `LICENSE.original` has the original's license. [`run.py`](run.py) runs all of them, and
[`results/`](results) keeps the numbers.

## Prototypes

> **These are not replacements yet.** Each one does a single task of the original library, and you can't install them. The
> numbers will change on the way.

We first tested 25 libraries with one task each. In 24 the Blood version was faster, and in 1 it was slower. One of them,
JiWER, is now complete and listed above.

"Python" and "Blood" are milliseconds for one typical task. Lower is better. "All cases" covers the other tests too, and
uses the more careful figure when two checks disagreed. A result says nothing about the parts that were not rebuilt.

#### Text and documents

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [Jinja2](https://github.com/pallets/jinja) | Templates | Render a list of 1,000 users, escaping on | 5.08 | 0.627 | 2.4 to 8 times faster | Loops, conditions and a few filters only. No macros, inheritance or includes. A name like `d.items` gives a different result on a dict. |
| [markdown-it-py](https://github.com/executablebooks/markdown-it-py) | Markdown to HTML | Render a 205 KB document | 23.1 | 0.335 | 57 to 130 times faster | Returns HTML only, without tokens or plugins, which is part of the gap. **It lets `javascript:` links through**, so it is not safe for untrusted text. |
| [Pygments](https://github.com/pygments/pygments) | Code highlighting | Highlight a 114,000-character Python file as HTML | 63.5 | 0.782 | 55 to 90 times faster | Only Python source to HTML, with default options. |
| [sqlparse](https://github.com/andialbrecht/sqlparse) | SQL splitting and formatting | Split one 348-byte query | 0.369 | 0.0025 | 137 to 265 times faster | Only splitting and upper or lower case. No `reindent` and no `parse()`. Refuses text that is not ASCII outside quotes and comments. |
| [ftfy](https://github.com/rspeer/python-ftfy) | Repairing broken Unicode text | Repair 2,000 mixed lines, 212 KB | 20.4 | 0.622 | 18 to 60 times faster | Only `fix_text` with default settings. |
| [chardet](https://github.com/chardet/chardet) | Detecting text encodings | Detect the encoding of 43 files | 52.5 | 25.2 | 1.2 to 2.9 times faster | Three stages are in Blood, and chardet does the rest. Very short inputs gain little. |
| [tabulate](https://github.com/astanin/python-tabulate) | Text tables | Format 20,000 rows with numbers given as text | 410 | 10.3 | 18 to 47 times faster | Default options, single-line cells and the simpler formats. The original does everything else. |

#### Files and data

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [pypdf](https://github.com/py-pdf/pypdf) | Reading PDF files | Extract the text of a 39-page report | 61.5 | 1.16 | 50 to 98 times faster | Simple fonts only. It refused 39 of the 54 PDFs in pypdf's own test folder. |
| [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) | Excel files | Read 200,000 mixed cells | 358 | 28.8 | 11 to 19 times faster on large files | Reads values only. No styles, formulas, comments or writing. It accepted a damaged file that openpyxl rejects. |
| [DeepDiff](https://github.com/qlustered/deepdiff) | Comparing nested data | Compare 2,000 records, about 1% changed | 348 | 6.0 | 19 to 66 times faster | **Wrong for data that is not JSON-like**, for example a tuple against a list. Most of the gap is work the prototype skips: against plain Python with the same few features it is 1.5 to 1.9 times faster on records. |
| [marshmallow](https://github.com/marshmallow-code/marshmallow) | Checking and loading records | Load 3,000 valid records | 48.8 | 1.40 | 20 to 36 times faster in batches, 7 to 17 otherwise | Common field types only. No hooks, custom fields or dumping. |
| [feedparser](https://github.com/kurtmckee/feedparser) | RSS and Atom feeds | Parse a feed with 100 posts, 346 KB | 73.7 | 3.02 | 14 to 28 times faster | Refuses what it does not cover, including 1,019 of the 2,242 files in feedparser's test suite. Timed on made-up feeds. |

#### Dates and calendars

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [python-dateutil](https://github.com/dateutil/dateutil) | Reading dates | Read 10,000 dates in 12 formats, one call each | 136 | 21.9 | 5 to 8 times faster | A new function for whole lists is 46 to 78 times faster, but dateutil has no such function. No fuzzy parsing. Python's own `fromisoformat` is faster for plain ISO dates. |
| [icalendar](https://github.com/PyCalendar/icalendar) | Calendar files | Read a calendar with 500 events | 116 | 31.5 | 3 to 4 times faster, 2 to 2.5 with repeated events | Common event files only, tested on made-up calendars. Repeated events were compared with [recurring-ical-events](https://github.com/PyCalendar/recurring-ical-events). |

#### Language and search

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [TheFuzz](https://github.com/seatgeek/thefuzz) | Fuzzy text matching | Find the best 5 of 10,000 names | 15.4 | 2.58 | 1.6 to 6 times faster | **About 3 times slower when both texts are over 64 characters and differ much in length.** The plain `ratio` scorer is a tie. Only Latin-1 text gains. |
| [NLTK](https://github.com/nltk/nltk) | Language processing | Split 3,890 lines into words | 178 | 6.15 | 3 to 37 times faster | Only the Porter stemmer and the word tokenizer. About half of the tokenizer gain comes from a timeout guard that the prototype does not have. Without it the gain is about 15 times. |
| [rank-bm25](https://github.com/dorianbrown/rank_bm25) | Ranking documents | Build an index of 8,000 paragraphs | 41.5 | 12.5 | 3 to 4 times faster | Queries were over 100 times faster, but mostly because of a better method. The same method in NumPy comes close. |
| [langdetect](https://github.com/Mimino666/langdetect) | Detecting languages | Detect the language of an English sentence | 0.949 | 0.0375 | 20 to 40 times faster on sentences | Part of the gain comes from a more compact language model. |

#### Machine learning and science

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [rouge-score](https://github.com/google-research/google-research/tree/master/rouge) | Scoring summaries | Score 100 short pairs, four scores | 175 | 2.74 | 11 to 79 times faster | `rougeL` alone on long texts gains more, mostly from a better method. With remembered word stems in Python the example would be about 25 to 30 times, by estimate. |
| [seqeval](https://github.com/chakki-works/seqeval) | Scoring sequence labels | F1 score for 50,000 tokens | 41.9 | 1.87 | 3 to 25 times faster | Averages and report text still come from seqeval. No strict mode. Part of the gain is a better method. |
| [NetworkX](https://github.com/networkx/networkx) | Graphs | PageRank for 20,000 nodes and 200,000 edges | 131 | 25.3 | 1.3 to 26 times faster | Four functions only, without most options. The path between two points had only a small, uncertain gain. |
| [python_speech_features](https://github.com/jameslyons/python_speech_features) | Audio features | MFCC features for 10 s of audio | 4.37 | 1.53 | about 3 times faster | Default settings. FFT sizes must be a power of two. |
| [FilterPy](https://github.com/rlabbe/filterpy) | Kalman filters | 2,000 steps with 4 states | 17.8 | 3.57 | 4 to 6.6 times faster with 2 to 9 states | **Slower above about 40 states:** about 3 times slower at 60 states and 7 times at 200. |
| [umap-learn](https://github.com/lmcinnes/umap) | Showing data in two dimensions | Layout step for 150 points | 98.3 | 130 | **12 to 44% slower** | The original already compiles this step with Numba. Its mode with 10 threads is faster still. |

### How the prototypes were measured

This is about the prototypes.

- Both versions ran in the same Python process on a Mac with Apple silicon, in turns, with the same input. The table shows
  the median time.
- The Blood time includes the call from Python. The task and the result are the same on both sides, except where the
  limits say otherwise.
- The results were compared with the original before timing.
- A second check rebuilt each prototype, repeated the comparisons and measured again. The Mac was busy, so treat all times
  as approximate.
- Some gains come from a better method or from skipped work, and not from the language. The limits say where we know this.

"Python" is the original library as you install it. Some of them, such as umap-learn, chardet and TheFuzz, already
use compiled code.

Mac on Blood is not affiliated with any of the original projects.
