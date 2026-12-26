import itertools
import random

import mor_ffi
import treys

port = mor_ffi.load("treys")
DECK = [r + s for r in "23456789TJQKA" for s in "shdc"]

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Ranking poker hands of 5 to 7 cards",
    "license": "MIT",
    "url": "https://github.com/ihendley/treys",
    "covers": "`Evaluator`, `PLOEvaluator` and the parts of `Card` that make and name cards",
    "limits": "No `Deck`, `hand_summary` or coloured cards. Ranks are computed instead of looked up, so an evaluator "
              "is ready at once. `evaluate_many` is an extra that treys does not have.",
}


def cases():
    a, b = treys.Evaluator(), port.Evaluator()
    p, q = treys.PLOEvaluator(), port.PLOEvaluator()
    rng = random.Random(1)

    def cards(names):
        return [treys.Card.new(n) for n in names]
    # Every combination of five ranks, mixed and in one suit, so that all 7,462 ranks occur.
    hands = []
    for ranks in itertools.combinations_with_replacement("23456789TJQKA", 5):
        if len(set(ranks)) > 1:
            taken = {r: iter("shdc") for r in ranks}
            hands.append(cards([r + next(taken[r]) for r in ranks[:-1]] + [ranks[-1] + list(taken[ranks[-1]])[-1]]))
            if len(set(ranks)) == 5:
                hands.append(cards([r + "d" for r in ranks]))
    yield "all kinds of hands", lambda: [a.evaluate(h, []) for h in hands], lambda: [b.evaluate(h, []) for h in hands]
    yield "all ranks", lambda: 7462, lambda: len({b.evaluate(h, []) for h in hands})
    yield "all kinds at once", lambda: [a.evaluate(h, []) for h in hands], lambda: b.evaluate_many(hands)
    for i in range(150):
        n = 5 + i % 3
        h = cards(rng.sample(DECK, n))
        yield f"{n} cards {i}", lambda: a.evaluate(h[:2], h[2:]), lambda: b.evaluate(h[:2], h[2:])
        o = cards(rng.sample(DECK, 9))
        yield f"omaha {i}", lambda: p.evaluate(o[:4], o[4:]), lambda: q.evaluate(o[:4], o[4:])
    for n in DECK + ["As ", "1s", "Ax", "A", ""]:
        yield f"card {n}", lambda: treys.Card.new(n), lambda: port.Card.new(n)
    for n in DECK[::7]:
        yield f"name {n}", lambda: treys.Card.int_to_str(treys.Card.new(n)), lambda: port.Card.int_to_str(port.Card.new(n))
    for bad in [["As"] * 5, ["As"] * 4, [], ["As", "As", "Ks", "Qs", "Js"], ["As", "As", "Kd", "Qs", "Js"],
                DECK[:8], ["2s"] * 7]:
        h = cards(bad)
        yield f"hand {bad}", lambda: a.evaluate(h, []), lambda: b.evaluate(h, [])
        yield f"omaha {bad}", lambda: p.evaluate(h[:4], h[4:]), lambda: q.evaluate(h[:4], h[4:])
    yield "no cards", lambda: a.evaluate([1, 2], [3, 4, 5]), lambda: b.evaluate([1, 2], [3, 4, 5])
    for r in [-1, 0, 1, 2, 10, 11, 166, 167, 322, 1599, 1600, 1609, 2467, 3325, 6185, 6186, 7462, 7463]:
        yield f"class {r}", lambda: a.class_to_string(a.get_rank_class(r)), lambda: b.class_to_string(b.get_rank_class(r))
        yield f"percent {r}", lambda: a.get_five_card_rank_percentage(r), lambda: b.get_five_card_rank_percentage(r)


def benches():
    a, b = treys.Evaluator(), port.Evaluator()
    p, q = treys.PLOEvaluator(), port.PLOEvaluator()
    rng = random.Random(2)
    deals = [[treys.Card.new(c) for c in rng.sample(DECK, 9)] for _ in range(200)]
    seven = [d[:7] for d in deals]
    yield ("200 hands of 7 cards", lambda: [a.evaluate(d[:2], d[2:7]) for d in deals],
           lambda: [b.evaluate(d[:2], d[2:7]) for d in deals])
    yield ("200 hands of 5 cards", lambda: [a.evaluate(d[:2], d[2:5]) for d in deals],
           lambda: [b.evaluate(d[:2], d[2:5]) for d in deals])
    yield ("200 Omaha hands", lambda: [p.evaluate(d[:4], d[4:]) for d in deals],
           lambda: [q.evaluate(d[:4], d[4:]) for d in deals])
    yield ("200 hands of 7 cards with the extra batch function", lambda: [a.evaluate(d[:2], d[2:7]) for d in deals],
           lambda: b.evaluate_many(seven))
