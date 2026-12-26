import itertools
import random

import deuces
import mor_ffi

port = mor_ffi.load("deuces")
DECK = [r + s for r in "23456789TJQKA" for s in "shdc"]

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Ranking poker hands of 5 to 7 cards",
    "license": "MIT",
    "url": "https://github.com/worldveil/deuces",
    "covers": "`Evaluator` with `evaluate`, `get_rank_class`, `class_to_string` and `get_five_card_rank_percentage`, and "
              "the parts of `Card` that make, name and take apart cards",
    "limits": "No `Deck`, `hand_summary`, `LookupTable` or printing of cards. Ranks are computed instead of looked up, so "
              "an evaluator is ready at once. `evaluate_many` is an extra that deuces does not have. The library treys is "
              "a newer version of deuces and has a port too.",
}


def cards(names):
    return [deuces.Card.new(n) for n in names]


def cases():
    a, b = deuces.Evaluator(), port.Evaluator()
    rng = random.Random(1)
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
    for i in range(300):
        n = 5 + i % 3
        h = cards(rng.sample(DECK, n))
        yield f"{n} cards {i}", lambda: a.evaluate(h[:2], h[2:]), lambda: b.evaluate(h[:2], h[2:])
    for n in DECK + ["As ", "1s", "Ax", "A", "", "é", "sA"]:
        yield f"card {n}", lambda: deuces.Card.new(n), lambda: port.Card.new(n)
    for c in cards(DECK[::7]):
        for f in ("int_to_str", "get_rank_int", "get_suit_int", "get_bitrank_int", "get_prime"):
            yield f"{f} {c}", lambda: getattr(deuces.Card, f)(c), lambda: getattr(port.Card, f)(c)
    yield "cards", lambda: deuces.Card.hand_to_binary(DECK), lambda: port.Card.hand_to_binary(DECK)
    for bad in [["As"] * 5, ["As"] * 4, [], ["As", "As", "Ks", "Qs", "Js"], ["As", "As", "Kd", "Qs", "Js"],
                DECK[:8], ["2s"] * 7]:
        h = cards(bad)
        yield f"hand {bad}", lambda: a.evaluate(h, []), lambda: b.evaluate(h, [])
    yield "no cards", lambda: a.evaluate([1, 2], [3, 4, 5]), lambda: b.evaluate([1, 2], [3, 4, 5])
    for r in [-1, 0, 1, 2, 10, 11, 166, 167, 322, 1599, 1600, 1609, 2467, 3325, 6185, 6186, 7462, 7463]:
        yield f"class {r}", lambda: a.class_to_string(a.get_rank_class(r)), lambda: b.class_to_string(b.get_rank_class(r))
        yield f"percent {r}", lambda: a.get_five_card_rank_percentage(r), lambda: b.get_five_card_rank_percentage(r)
    for c in (0, 10):
        yield f"class name {c}", lambda: a.class_to_string(c), lambda: b.class_to_string(c)


def benches():
    a, b = deuces.Evaluator(), port.Evaluator()
    rng = random.Random(2)
    deals = [cards(rng.sample(DECK, 7)) for _ in range(200)]
    for n in (7, 6, 5):
        yield (f"200 hands of {n} cards", lambda: [a.evaluate(d[:2], d[2:n]) for d in deals],
               lambda: [b.evaluate(d[:2], d[2:n]) for d in deals])
    yield ("200 hands of 7 cards with the extra batch function", lambda: [a.evaluate(d[:2], d[2:7]) for d in deals],
           lambda: b.evaluate_many(deals))
