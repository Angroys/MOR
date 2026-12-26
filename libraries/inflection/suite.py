import random

import inflection
import mor_ffi

port = mor_ffi.load("inflection")

LIBRARY = {
    "topic": "text",
    "purpose": "Plurals, CamelCase, snake_case, titles and slugs, as in Ruby on Rails",
    "license": "MIT",
    "url": "https://github.com/jpvanhal/inflection",
    "covers": "All functions of the library",
    "limits": "ASCII text without line breaks, except in `parameterize` and `transliterate`, which use Python's own "
              "`unicodedata` for accents. The separator of `parameterize` is at most one sign.",
}
WORDS = """post octopus sheep word CamelOctopus octopi virus viri ox oxen oxenford mouse mice louse lice passerby passersby
matrix matrices vertex vertices index indices box boxes church class dish city cities day soliloquy hive hives elf wolf
wife safe giraffe knife analysis analyses datum data medium media buffalo potato tomato tomatoes bus buses alias aliases
status statuses bias atlas gas gases natural_gas biogas axis axes testis testes crisis crises shoe shoes foe foes photo
database databases quiz quizzes movie movies series species reserve reserves native natives archive thesis theses
synopsis prognosis parenthesis diagnosis basis bases news ss s us a y qu fe ves person people man men woman women human
humans child children sex sexes move moves cow cows kine zombie goose geese mongoose foot feet money pasta rice price
jellyfish jelly-fish my_fish equipment information jeans diabetes xis xes ies moose Bus QUIZ OX PERSON Cow KINE MAN""".split()


def cases():
    rng = random.Random(1)
    words = WORDS + [w.upper() for w in WORDS] + [w.capitalize() for w in WORDS] + ["big_" + w for w in WORDS] + ["", " "]
    words += ["".join(rng.choice("abceiosuxyzfvhtmlrgn_-A") for _ in range(rng.randrange(1, 8))) for _ in range(500)]
    for w in words:
        for name in ["pluralize", "singularize", "tableize"]:
            yield f"{name} {w!r}", lambda: getattr(inflection, name)(w), lambda: getattr(port, name)(w)
    texts = ["HTMLTidyGenerator", "device_type", "IOError", "author_id", "_id", "x-men: the last stand", "TheManWithoutAPast",
             "raiders_of_the_lost_ark", "2ND part", "the 21ST century", "11THAnd", "it's o'clock 'quoted'", "__a__b_", "a", "",
             "Donald E. Knuth", "\u00e4rger & stra\u00dfe", "\ufb01ne", "a--b", "-a-", "  ", "1st2nd3rd", "a1B2c3D4", "caf\u00e9\n"]
    letters = "abcABC123 _-'.:stndrhSTNDRH"
    texts += ["".join(rng.choice(letters) for _ in range(rng.randrange(1, 16))) for _ in range(400)]
    for t in texts:
        for name in ["camelize", "underscore", "humanize", "titleize", "parameterize", "dasherize", "transliterate"]:
            yield f"{name} {t!r}", lambda: getattr(inflection, name)(t), lambda: getattr(port, name)(t)
        yield f"camelize lower {t!r}", lambda: inflection.camelize(t, False), lambda: port.camelize(t, False)
        for sep in ["", "_", "+", ".", " ", "--"]:
            yield f"slug {sep!r} {t!r}", lambda: inflection.parameterize(t, sep), lambda: port.parameterize(t, sep)
    for n in [*range(0, 125), -1, -11, 1021, 10**30 + 2, "7", 2.7, "x"]:
        yield f"ordinal {n}", lambda: inflection.ordinal(n), lambda: port.ordinal(n)
        yield f"ordinalize {n}", lambda: inflection.ordinalize(n), lambda: port.ordinalize(n)


def benches():
    words = [w for w in WORDS for _ in range(3)]
    names = ["HTMLTidyGenerator", "deviceType", "ActiveModelErrors", "getHTTPResponseCode", "simple", "UserAccountId"] * 60
    snake = [inflection.underscore(n) for n in names]
    yield (f"Pluralize {len(words)} words", lambda: [inflection.pluralize(w) for w in words],
           lambda: [port.pluralize(w) for w in words])
    yield (f"Singularize {len(words)} words", lambda: [inflection.singularize(w) for w in words],
           lambda: [port.singularize(w) for w in words])
    yield ("Turn 360 names into snake_case", lambda: [inflection.underscore(n) for n in names],
           lambda: [port.underscore(n) for n in names])
    yield ("Turn 360 names into CamelCase", lambda: [inflection.camelize(n) for n in snake],
           lambda: [port.camelize(n) for n in snake])
