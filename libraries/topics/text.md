# Text: 19 Python libraries in Blood

Ports for words, numbers in words, sorting and scripts. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [inflect-blood](../../../../../inflect-blood) | Numbers in words, ordinals, and "a" or "an" | 200 numbers below a billion in words | 18.7 | 0.665 | 18 to 28 times faster |
| [inflection-blood](../../../../../inflection-blood) | Plurals, CamelCase, snake_case, titles and slugs, as in Ruby on Rails | Pluralize 444 words | 8.33 | 1.05 | from about the same to 9.8 times faster |
| [jaconv-blood](../../../../../jaconv-blood) | Hiragana, katakana, half-width and full-width Japanese text | Katakana to hiragana, 3,600 characters | 0.211 | 0.0693 | from 6.7 times slower to 107 times faster |
| [jamo-blood](../../../../../jamo-blood) | Hangul syllables to letters and back | Split 4,000 syllables | 2.95 | 0.128 | 8.7 to 122 times faster |
| [jellyfish-blood](../../../../../jellyfish-blood) (compiled) | Text distances and phonetic codes | Levenshtein for 375 pairs of names | 0.344 | 0.758 | from 6.1 times slower to 3.6 times faster |
| [metaphone-blood](../../../../../metaphone-blood) | Double Metaphone codes, which are the same for words that sound alike | 138 names and words | 0.702 | 0.196 | 2.2 to 35 times faster |
| [natsort-blood](../../../../../natsort-blood) | Natural sort order, with a2 before a10 | Sort 5,000 file names | 38.1 | 3.51 | 11 to 15 times faster |
| [num2words-blood](../../../../../num2words-blood) | Numbers written as words | 200 numbers below a billion | 20.9 | 0.699 | 2.7 to 30 times faster |
| [pyjarowinkler-blood](../../../../../pyjarowinkler-blood) | Jaro and Jaro-Winkler similarity of two texts | Compare 560 pairs of names | 2.75 | 1.75 | 1.6 to 7.1 times faster |
| [pyphen-blood](../../../../../pyphen-blood) | Hyphenation | Hyphenate 500 words, seen for the first time | 12.7 | 2.2 | from 2.3 times slower to 5.8 times faster |
| [pyphonetics-blood](../../../../../pyphonetics-blood) | Soundex, Metaphone and four more codes for words that sound alike | Soundex of 61 names | 0.231 | 0.125 | 1.8 to 8.0 times faster |
| [roman-blood](../../../../../roman-blood) | Roman numerals | Read 1,000 numerals, one call each | 2.79 | 1.05 | from 1.6 times slower to 5.9 times faster |
| [simhash-blood](../../../../../simhash-blood) (compiled) | Fingerprints that show which texts are nearly the same | Fingerprint 10 texts of 200 words | 11.8 | 1.16 | 2.2 to 10 times faster |
| [smartypants-blood](../../../../../smartypants-blood) | Curly quotes, dashes and ellipses for HTML text | A web page of 9 KB | 0.74 | 0.0211 | 14 to 35 times faster |
| [snowballstemmer-blood](../../../../../snowballstemmer-blood) | Word stems for search | Stem a list of 1000 words | 116 | 0.573 | 42 to 203 times faster |
| [textdistance-blood](../../../../../textdistance-blood) | Similarity of texts | Jaccard for 100 pairs of words | 1.44 | 0.297 | 4.8 to 485 times faster |
| [titlecase-blood](../../../../../titlecase-blood) | Headlines in title case | 100 headlines, one call each | 9.77 | 0.289 | 11 to 135 times faster |
| [wcwidth-port-blood](../../../../../wcwidth-port-blood) (compiled) | How many terminal cells a text takes | 500 mixed lines, one call each | 0.098 | 0.861 | from 13 times slower to 3.3 times slower |
| [word2number-blood](../../../../../word2number-blood) | English number words to numbers | Read 500 numbers in the millions | 2.51 | 1.19 | from 1.2 times slower to 2.1 times faster |

"Compiled" means that the original already uses compiled code.
