# Language processing: 7 Python libraries in Blood

Ports for translation scores, word pieces and sentiment. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [budoux-blood](../../../../../budoux-blood) | Line breaks between phrases for Japanese, Chinese and Thai | Split 8 Japanese sentences | 0.382 | 0.0328 | from 14 times slower to 38 times faster |
| [hyphenate-blood](../../../../../hyphenate-blood) | Hyphenation of English words | Hyphenate 500 words | 8.11 | 1.95 | 4.2 to 16 times faster |
| [sacrebleu-port-blood](../../../../../sacrebleu-port-blood) | Scoring translations against references with BLEU | 300 sentences, one reference each | 76.9 | 3.53 | 12 to 22 times faster |
| [subword-nmt-blood](../../../../../subword-nmt-blood) | Word pieces for translation models (BPE) | Split 1,000 words, first time | 8.41 | 0.201 | from 2.4 times slower to 42 times faster |
| [syllapy-blood](../../../../../syllapy-blood) | Counting the syllables of English words | Count the syllables of 88 words of a text | 0.106 | 0.0882 | 1.2 to 3.9 times faster |
| [tinysegmenter-blood](../../../../../tinysegmenter-blood) | Splitting Japanese text into words without a dictionary | Split 15 sentences | 4.37 | 0.0763 | 57 to 117 times faster |
| [vadersentiment-blood](../../../../../vadersentiment-blood) | Whether a short English text is positive or negative | 100 short posts, one by one | 8.19 | 0.65 | 6.3 to 73 times faster |

"Compiled" means that the original already uses compiled code.
