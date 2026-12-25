# Python libraries in Blood

Can a Python library get faster when its slow part is written in [Blood](https://github.com/anomalyco/blood)? We tested 25
popular libraries. In 24 the Blood version was faster than the original, and in 1 it was slower.

> **These are prototypes, not replacements.** Each one does a single task of the original library. None is published yet,
> so you can't install them. They are now being turned into exact copies, and the numbers will change on the way.

[Back to Mac on Blood](../README.md) · [Results](#results) · [How it was measured](#how-it-was-measured) · [Ask for a library](../../../issues/new/choose)

## Results

"Python" and "Blood" are milliseconds for one typical task. Lower is better. "All cases" covers the other tests too, and
uses the more careful figure when two checks disagreed. A result says nothing about the parts that were not rebuilt.

### Text and documents

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [Jinja2](https://github.com/pallets/jinja) | Templates | Render a list of 1,000 users, escaping on | 5.08 | 0.627 | 2.4 to 8 times faster | Loops, conditions and a few filters only. No macros, inheritance or includes. A name like `d.items` gives a different result on a dict. |
| [markdown-it-py](https://github.com/executablebooks/markdown-it-py) | Markdown to HTML | Render a 205 KB document | 23.1 | 0.335 | 57 to 130 times faster | Returns HTML only, without tokens or plugins, which is part of the gap. **It lets `javascript:` links through**, so it is not safe for untrusted text. |
| [Pygments](https://github.com/pygments/pygments) | Code highlighting | Highlight a 114,000-character Python file as HTML | 63.5 | 0.782 | 55 to 90 times faster | Only Python source to HTML, with default options. |
| [sqlparse](https://github.com/andialbrecht/sqlparse) | SQL splitting and formatting | Split one 348-byte query | 0.369 | 0.0025 | 137 to 265 times faster | Only splitting and upper or lower case. No `reindent` and no `parse()`. Refuses text that is not ASCII outside quotes and comments. |
| [ftfy](https://github.com/rspeer/python-ftfy) | Repairing broken Unicode text | Repair 2,000 mixed lines, 212 KB | 20.4 | 0.622 | 18 to 60 times faster | Only `fix_text` with default settings. |
| [chardet](https://github.com/chardet/chardet) | Detecting text encodings | Detect the encoding of 43 files | 52.5 | 25.2 | 1.2 to 2.9 times faster | Three stages are in Blood, and chardet does the rest. Very short inputs gain little. |
| [tabulate](https://github.com/astanin/python-tabulate) | Text tables | Format 20,000 rows with numbers given as text | 410 | 10.3 | 18 to 47 times faster | Default options, single-line cells and the simpler formats. The original does everything else. |

### Files and data

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [pypdf](https://github.com/py-pdf/pypdf) | Reading PDF files | Extract the text of a 39-page report | 61.5 | 1.16 | 50 to 98 times faster | Simple fonts only. It refused 39 of the 54 PDFs in pypdf's own test folder. |
| [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) | Excel files | Read 200,000 mixed cells | 358 | 28.8 | 11 to 19 times faster on large files | Reads values only. No styles, formulas, comments or writing. It accepted a damaged file that openpyxl rejects. |
| [DeepDiff](https://github.com/qlustered/deepdiff) | Comparing nested data | Compare 2,000 records, about 1% changed | 348 | 6.0 | 19 to 66 times faster | **Wrong for data that is not JSON-like**, for example a tuple against a list. Most of the gap is work the prototype skips: against plain Python with the same few features it is 1.5 to 1.9 times faster on records. |
| [marshmallow](https://github.com/marshmallow-code/marshmallow) | Checking and loading records | Load 3,000 valid records | 48.8 | 1.40 | 20 to 36 times faster in batches, 7 to 17 otherwise | Common field types only. No hooks, custom fields or dumping. |
| [feedparser](https://github.com/kurtmckee/feedparser) | RSS and Atom feeds | Parse a feed with 100 posts, 346 KB | 73.7 | 3.02 | 14 to 28 times faster | Refuses what it does not cover, including 1,019 of the 2,242 files in feedparser's test suite. Timed on made-up feeds. |

### Dates and calendars

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [python-dateutil](https://github.com/dateutil/dateutil) | Reading dates | Read 10,000 dates in 12 formats, one call each | 136 | 21.9 | 5 to 8 times faster | A new function for whole lists is 46 to 78 times faster, but dateutil has no such function. No fuzzy parsing. Python's own `fromisoformat` is faster for plain ISO dates. |
| [icalendar](https://github.com/PyCalendar/icalendar) | Calendar files | Read a calendar with 500 events | 116 | 31.5 | 3 to 4 times faster, 2 to 2.5 with repeated events | Common event files only, tested on made-up calendars. Repeated events were compared with [recurring-ical-events](https://github.com/PyCalendar/recurring-ical-events). |

### Language and search

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [TheFuzz](https://github.com/seatgeek/thefuzz) | Fuzzy text matching | Find the best 5 of 10,000 names | 15.4 | 2.58 | 1.6 to 6 times faster | **About 3 times slower when both texts are over 64 characters and differ much in length.** The plain `ratio` scorer is a tie. Only Latin-1 text gains. |
| [NLTK](https://github.com/nltk/nltk) | Language processing | Split 3,890 lines into words | 178 | 6.15 | 3 to 37 times faster | Only the Porter stemmer and the word tokenizer. About half of the tokenizer gain comes from a timeout guard that the prototype does not have. Without it the gain is about 15 times. |
| [rank-bm25](https://github.com/dorianbrown/rank_bm25) | Ranking documents | Build an index of 8,000 paragraphs | 41.5 | 12.5 | 3 to 4 times faster | Queries were over 100 times faster, but mostly because of a better method. The same method in NumPy comes close. |
| [langdetect](https://github.com/Mimino666/langdetect) | Detecting languages | Detect the language of an English sentence | 0.949 | 0.0375 | 20 to 40 times faster on sentences | Part of the gain comes from a more compact language model. |

### Machine learning and science

| Library | For | Task measured | Python (ms) | Blood (ms) | All cases | Limits |
| --- | --- | --- | ---: | ---: | --- | --- |
| [rouge-score](https://github.com/google-research/google-research/tree/master/rouge) | Scoring summaries | Score 100 short pairs, four scores | 175 | 2.74 | 11 to 79 times faster | `rougeL` alone on long texts gains more, mostly from a better method. With remembered word stems in Python the example would be about 25 to 30 times, by estimate. |
| [JiWER](https://github.com/jitsi/jiwer) | Speech recognition errors | Compare 2,000 sentences word by word | 35.1 | 12.3 | 2 to 4 times faster | Default settings only. It does not check that every item is text. |
| [seqeval](https://github.com/chakki-works/seqeval) | Scoring sequence labels | F1 score for 50,000 tokens | 41.9 | 1.87 | 3 to 25 times faster | Averages and report text still come from seqeval. No strict mode. Part of the gain is a better method. |
| [NetworkX](https://github.com/networkx/networkx) | Graphs | PageRank for 20,000 nodes and 200,000 edges | 131 | 25.3 | 1.3 to 26 times faster | Four functions only, without most options. The path between two points had only a small, uncertain gain. |
| [python_speech_features](https://github.com/jameslyons/python_speech_features) | Audio features | MFCC features for 10 s of audio | 4.37 | 1.53 | about 3 times faster | Default settings. FFT sizes must be a power of two. |
| [FilterPy](https://github.com/rlabbe/filterpy) | Kalman filters | 2,000 steps with 4 states | 17.8 | 3.57 | 4 to 6.6 times faster with 2 to 9 states | **Slower above about 40 states:** about 3 times slower at 60 states and 7 times at 200. |
| [umap-learn](https://github.com/lmcinnes/umap) | Showing data in two dimensions | Layout step for 150 points | 98.3 | 130 | **12 to 44% slower** | The original already compiles this step with Numba. Its mode with 10 threads is faster still. |

## How it was measured

- Both versions ran in the same Python process on a Mac with Apple silicon, in turns, with the same input. The table shows
  the median time.
- The Blood time includes the call from Python. The task and the result are the same on both sides, except where the
  limits say otherwise.
- The results were compared with the original before timing.
- A second check rebuilt each prototype, repeated the comparisons and measured again. The Mac was busy, so treat all times
  as approximate.
- Some gains come from a better method or from skipped work, and not from the language. The limits say where we know this.

"Python" is the original library as you install it. Some of them, such as umap-learn, chardet, TheFuzz and JiWER, already
use compiled code.

Mac on Blood is not affiliated with any of the original projects.
