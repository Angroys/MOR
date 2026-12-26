import random

import mor_ffi
import tinysegmenter

port = mor_ffi.load("tinysegmenter")
original_segmenter, port_segmenter = tinysegmenter.TinySegmenter(), port.TinySegmenter()

LIBRARY = {
    "topic": "nlp",
    "purpose": "Splitting Japanese text into words without a dictionary",
    "license": "BSD-3-Clause",
    "url": "https://github.com/SamuraiT/tinysegmenter",
    "covers": "`TinySegmenter` with `tokenize`",
    "limits": "The port adds the small tables of weights together beforehand and looks each character up once, which is "
              "a part of its gain.",
}
TEXT = """吾輩は猫である。名前はまだ無い。どこで生れたかとんと見当がつかぬ。何でも薄暗いじめじめした所でニャーニャー泣いていた事だけは記憶している。
吾輩はここで始めて人間というものを見た。しかもあとで聞くとそれは書生という人間中で一番獰悪な種族であったそうだ。
この書生というのは時々我々を捕えて煮て食うという話である。しかしその当時は何という考もなかったから別段恐しいとも思わなかった。
東京都の人口は、2020年10月1日現在で約1,400万人です。「これは、ペンですか？」と、田中さんは言いました。
ＪＲ新宿駅から徒歩５分。ｶﾀｶﾅとＡＢＣ、Straßeやcaféも混ざった文章。十二月二十四日、一億三千万人が東京都につい
てニュースを見ている。スマートフォンのアプリケーションをダウンロードしてください。という訳で、いただきます…"""


def cases():
    rng = random.Random(1)
    lines = TEXT.split("\n")
    texts = ["", "私", " ", "\n", "私の名前は中野です", "TinySegmenterは25kBで書かれています。", "a", "ab", "あ" * 300, "B1あ",
             "E1E2", "\U0001f600\U00020bb7野家", "\ud800あ", "12月", TEXT] + lines
    for _ in range(500):
        line = rng.choice(lines)
        a = rng.randrange(len(line))
        texts.append(line[a:a + rng.randrange(1, 30)])
    letters = sorted(set(TEXT)) + list("、。「」〇一二三十百〓々ヵヶ−.,1あいうえおっんアン")
    texts += ["".join(rng.choice(letters) for _ in range(rng.randrange(1, 40))) for _ in range(1500)]
    texts += ["".join(chr(rng.choice([rng.randrange(0x20, 0x250), rng.randrange(0x3000, 0x3100), rng.randrange(0x4DF0, 0x9FFF),
                                      rng.randrange(0xFF00, 0xFFEF)])) for _ in range(20)) for _ in range(500)]
    for text in texts:
        yield f"tokenize {text[:20]!r}", lambda: original_segmenter.tokenize(text), lambda: port_segmenter.tokenize(text)
    for bad in [None, 5]:
        yield f"tokenize {bad}", lambda: original_segmenter.tokenize(bad), lambda: port_segmenter.tokenize(bad)


def benches():
    lines = [line for line in TEXT.split("\n")]
    sentences = [s + "。" for s in TEXT.replace("\n", "").split("。") if s]
    long = TEXT * 10
    yield (f"Split {len(sentences)} sentences", lambda: [original_segmenter.tokenize(s) for s in sentences],
           lambda: [port_segmenter.tokenize(s) for s in sentences])
    yield (f"Split {len(lines)} paragraphs", lambda: [original_segmenter.tokenize(s) for s in lines],
           lambda: [port_segmenter.tokenize(s) for s in lines])
    yield f"Split a text of {len(long):,} characters", lambda: original_segmenter.tokenize(long), lambda: port_segmenter.tokenize(long)
