"""deuces in Blood: `Card` and `Evaluator`."""
import array
import struct

import mor_ffi

_lib = mor_ffi.Library("deuces")
_evaluate = _lib.function("deuces_evaluate", "[u32]")
_evaluate_many = _lib.scalar("deuces_evaluate_many", "[u32] u64 mut[i64]")
_view = mor_ffi.view
_PACK = {n: struct.Struct(f"={n}I").pack for n in (5, 6, 7)}

_LIMITS = (10, 166, 322, 1599, 1609, 2467, 3325, 6185, 7462)
_NAMES = ("Straight Flush", "Four of a Kind", "Full House", "Flush", "Straight", "Three of a Kind", "Two Pair", "Pair",
          "High Card")


class Card:
    """Cards are integers: `Card.new("As")`."""
    STR_RANKS = "23456789TJQKA"
    INT_RANKS = range(13)
    PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41]
    CHAR_RANK_TO_INT_RANK = {c: i for i, c in enumerate(STR_RANKS)}
    CHAR_SUIT_TO_INT_SUIT = {"s": 1, "h": 2, "d": 4, "c": 8}
    INT_SUIT_TO_CHAR_SUIT = "xshxdxxxc"

    @staticmethod
    def new(string):
        rank = Card.CHAR_RANK_TO_INT_RANK[string[0]]
        suit = Card.CHAR_SUIT_TO_INT_SUIT[string[1]]
        return 1 << rank << 16 | suit << 12 | rank << 8 | Card.PRIMES[rank]

    @staticmethod
    def int_to_str(card_int):
        return Card.STR_RANKS[card_int >> 8 & 15] + Card.INT_SUIT_TO_CHAR_SUIT[card_int >> 12 & 15]

    @staticmethod
    def get_rank_int(card_int):
        return card_int >> 8 & 15

    @staticmethod
    def get_suit_int(card_int):
        return card_int >> 12 & 15

    @staticmethod
    def get_bitrank_int(card_int):
        return card_int >> 16 & 0x1FFF

    @staticmethod
    def get_prime(card_int):
        return card_int & 0x3F

    @staticmethod
    def hand_to_binary(card_strs):
        return [Card.new(c) for c in card_strs]


def _failed(rank):
    _lib.check()
    mor_ffi.refuse("deuces_evaluate", rank)


class Evaluator:
    def evaluate(self, cards, board):
        cards = cards + board
        n = len(cards)
        pack = _PACK[n]
        try:
            cards = pack(*cards)
        except struct.error:
            raise mor_ffi.Unsupported("numbers that are not cards") from None
        rank = _evaluate(cards, n)
        return rank if rank > 0 else _failed(rank)

    def evaluate_many(self, hands):
        """Not in deuces: the ranks of many hands with the same number of cards."""
        size = len(hands[0]) if hands else 5
        if not 5 <= size <= 7 or any(len(h) != size for h in hands):
            raise ValueError("all hands must have the same length, 5 to 7")
        cards = array.array("I", [c for h in hands for c in h])
        out = array.array("q", bytes(8 * len(hands)))
        if hands:
            code = _evaluate_many(*_view(cards), size, *_view(out))
            if code < 0:
                _failed(code)
        return out.tolist()

    def get_rank_class(self, hr):
        if hr < 0:
            return 2  # as in deuces, where only the first class checks for this
        for i, limit in enumerate(_LIMITS):
            if hr <= limit:
                return i + 1
        raise ValueError("no such rank")

    def class_to_string(self, class_int):
        if not 1 <= class_int <= 9:
            raise KeyError(class_int)
        return _NAMES[class_int - 1]

    def get_five_card_rank_percentage(self, hand_rank):
        return float(hand_rank) / 7462.0
