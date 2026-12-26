import json
import pathlib
import random

import budoux
import mor_ffi

port = mor_ffi.load("budoux")

LIBRARY = {
    "topic": "nlp",
    "purpose": "Line breaks between phrases for Japanese, Chinese and Thai",
    "license": "Apache-2.0",
    "url": "https://github.com/google/budoux",
    "covers": "`Parser` with `parse` and `parse_boundaries`, your own models, and the four parsers for Japanese, simplified and "
              "traditional Chinese and Thai with the models of the original",
    "limits": "No HTML and no command line. The scores of your own model must be whole numbers. The combining marks are "
              "those of Unicode 14, as in Python 3.11. The port looks up each run of characters once and not for each "
              "weight, which is a part of its gain.",
}
LOADERS = {"ja": "load_default_japanese_parser", "zh-hans": "load_default_simplified_chinese_parser",
           "zh-hant": "load_default_traditional_chinese_parser", "th": "load_default_thai_parser"}
TEXTS = {
    "ja": """今日は天気です。
吾輩は猫である。名前はまだ無い。どこで生れたかとんと見当がつかぬ。何でも薄暗いじめじめした所でニャーニャー泣いていた事だけは記憶している。
水と生命の惑星「地球」では、様々な生き物が暮らしています。あなたに寄り添う最先端のテクノロジー。
Google の使命は、世界中の情報を整理し、世界中の人がアクセスできて使えるようにすることです。""",
    "zh-hans": """今天是晴天。
我们的使命是整合全球信息，供大众使用，让人人受益。北京是中华人民共和国的首都，也是全国的政治和文化中心。
他说：“明天我们一起去图书馆学习吧！”然后就走了。2023年10月，公司发布了新的产品。""",
    "zh-hant": """今天是晴天。
我們的使命是匯整全球資訊，供大眾使用，使人人受惠。臺北市是中華民國的首都，也是政治和文化的中心。
他說：「明天我們一起去圖書館學習吧！」然後就走了。""",
    "th": """วันนี้อากาศดี
พันธกิจของเราคือการจัดระเบียบข้อมูลในโลกนี้และทำให้เข้าถึงได้และมีประโยชน์ในทุกที่
กรุงเทพมหานครเป็นเมืองหลวงและนครที่มีประชากรมากที่สุดของประเทศไทย""",
}
ODD = ["\u200b", "\u200d", "\u3099", "\ufe0f", "\U0001f1ef", "\U0001f1f5", "\U0001f469", "\U0001f3fd", "\r", "\n", "\uff9e", "a", " ",
       "\U000e0067", "\u200c", "\u0301", "\u0e33"]


def cases():
    rng = random.Random(1)
    for lang, loader in LOADERS.items():
        a, b = getattr(budoux, loader)(), getattr(port, loader)()
        yield f"model {lang}", lambda: a.model, lambda: b.model
        text = TEXTS[lang]
        lines = text.split("\n")
        letters = sorted(set(text))
        tests = ["", lines[0][0], "\u200b", "\u200b\u200b", lines[1] * 5, "\ud800" + lines[0], text] + lines
        for _ in range(150):
            line = rng.choice(lines)
            at = rng.randrange(len(line))
            tests.append(line[at:at + rng.randrange(1, 40)])
        tests += ["".join(rng.choice(letters) for _ in range(rng.randrange(1, 40))) for _ in range(250)]
        for _ in range(300):
            mixed = list(rng.choice(lines)[:40])
            for _ in range(rng.randrange(1, 9)):
                mixed.insert(rng.randrange(len(mixed) + 1), rng.choice(ODD))
            tests.append("".join(mixed))
        for t in tests:
            yield f"{lang} {t[:20]!r}", lambda: a.parse(t), lambda: b.parse(t)
            yield f"{lang} boundaries {t[:20]!r}", lambda: a.parse_boundaries(t), lambda: b.parse_boundaries(t)
        for bad in [None, 3]:
            yield f"{lang} {bad}", lambda: a.parse(bad), lambda: b.parse(bad)
    for i in range(150):  # an accent or a flag can only be seen to stay in its place if the model wants a split everywhere
        groups = {g: {"".join(rng.choice("abc" + "".join(ODD)) for _ in range(rng.choice([n, n, n, 2]))): rng.randrange(-90, 100)
                      for _ in range(rng.randrange(0, 25))} for g, n in
                  [("UW1", 1), ("UW2", 1), ("UW3", 1), ("UW4", 1), ("UW5", 1), ("UW6", 1), ("BW1", 2), ("BW2", 2), ("BW3", 2),
                   ("TW1", 3), ("TW2", 3), ("TW3", 3), ("TW4", 3)] if rng.random() < 0.9}
        if i % 2:
            groups["other"] = {"x": -rng.randrange(3000)}
        t = "".join(rng.choice("abc" + "".join(ODD)) for _ in range(60))
        yield f"own model {i}", lambda: budoux.Parser(groups).parse(t), lambda: port.Parser(groups).parse(t)
    marks = [chr(c) for c in [*range(0x2FE, 0x3300), *range(0xA000, 0xAC10), *range(0xF900, 0x10000), *range(0x10000, 0x20000, 7),
                              *range(0xE0000, 0xE0200)] if c != 0x200B]
    model = {"UW1": {"a": -1}}
    yield ("every mark", lambda: [budoux.Parser(model).parse_boundaries("a" + c) for c in marks],
           lambda: [port.Parser(model).parse_boundaries("a" + c) for c in marks])
    yield "scores with a fraction", lambda: budoux.Parser({"UW1": {"a": 1.5}}).parse("aab"), lambda: port.Parser({"UW1": {"a": 1.5}}).parse("aab")


def benches():
    a, b = budoux.load_default_japanese_parser(), port.load_default_japanese_parser()
    c, d = budoux.load_default_simplified_chinese_parser(), port.load_default_simplified_chinese_parser()
    sentences = [s + "。" for s in TEXTS["ja"].replace("\n", "").split("。") if s]
    long = TEXTS["ja"].replace("\n", "") * 10
    chinese = TEXTS["zh-hans"].split("\n")
    model = json.loads(pathlib.Path(budoux.parser.MODEL_DIR, "ja.json").read_text("utf-8"))
    yield f"Split {len(sentences)} Japanese sentences", lambda: [a.parse(s) for s in sentences], lambda: [b.parse(s) for s in sentences]
    yield f"Split {len(chinese)} Chinese paragraphs", lambda: [c.parse(s) for s in chinese], lambda: [d.parse(s) for s in chinese]
    yield f"Split a Japanese text of {len(long):,} characters", lambda: a.parse(long), lambda: b.parse(long)
    yield "Make a parser from a model", lambda: budoux.Parser(model).parse("今日は天気です。"), lambda: port.Parser(model).parse("今日は天気です。")
