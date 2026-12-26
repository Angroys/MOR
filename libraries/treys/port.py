"""treys in Blood: `Card`, `Evaluator` and `PLOEvaluator`."""
import array

import mor_ffi

_lib = mor_ffi.Library("treys")
_evaluate = _lib.function("treys_evaluate", "u64 u32 u32 u32 u32 u32 u32 u32")
_evaluate_many = _lib.scalar("treys_evaluate_many", "[u32] u64 mut[i64]")
_evaluate_plo = _lib.scalar("treys_evaluate_plo", "[u32] [u32]")
_view = mor_ffi.view

_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
_LIMITS = (1, 10, 166, 322, 1599, 1609, 2467, 3325, 6185, 7462)
_NAMES = ("Royal Flush", "Straight Flush", "Four of a Kind", "Full House", "Flush", "Straight", "Three of a Kind",
          "Two Pair", "Pair", "High Card")


class Card:
    """Cards are integers: `Card.new("As")`."""
    STR_RANKS = "23456789TJQKA"
    CHAR_RANK_TO_INT_RANK = {c: i for i, c in enumerate(STR_RANKS)}
    CHAR_SUIT_TO_INT_SUIT = {"s": 1, "h": 2, "d": 4, "c": 8}
    INT_SUIT_TO_CHAR_SUIT = "xshxdxxxc"

    @staticmethod
    def new(string):
        rank = Card.CHAR_RANK_TO_INT_RANK[string[0]]
        suit = Card.CHAR_SUIT_TO_INT_SUIT[string[1]]
        return 1 << rank << 16 | suit << 12 | rank << 8 | _PRIMES[rank]

    @staticmethod
    def int_to_str(card_int):
        return Card.STR_RANKS[card_int >> 8 & 15] + Card.INT_SUIT_TO_CHAR_SUIT[card_int >> 12 & 15]

    @staticmethod
    def hand_to_binary(card_strs):
        return [Card.new(c) for c in card_strs]


def _result(rank):
    if rank > 0:
        return rank
    _lib.check()
    mor_ffi.refuse("treys_evaluate", rank)


def _known(cards):
    if min(cards, default=0) < 0 or max(cards, default=0) >> 32:
        raise mor_ffi.Unsupported("numbers that are not cards")


class Evaluator:
    HAND_LENGTH = 2
    BOARD_LENGTH = 5

    def evaluate(self, hand, board):
        cards = hand + board
        n = len(cards)
        if not 5 <= n <= 7:
            raise KeyError(n)
        _known(cards)
        return _result(_evaluate(n, *cards, *(0, 0)[:7 - n]))

    def evaluate_many(self, hands):
        """Not in treys: the ranks of many hands with the same number of cards."""
        size = len(hands[0]) if hands else 5
        if not 5 <= size <= 7 or any(len(h) != size for h in hands):
            raise ValueError("all hands must have the same length, 5 to 7")
        cards = array.array("I", [c for h in hands for c in h])
        out = array.array("q", bytes(8 * len(hands)))
        if hands:
            _result(_evaluate_many(*_view(cards), size, *_view(out)))
        return out.tolist()

    def get_rank_class(self, hr):
        for i, limit in enumerate(_LIMITS):
            if hr <= limit and (i or hr >= 0):
                return i
        raise Exception("Inavlid hand rank, cannot return rank class")

    def class_to_string(self, class_int):
        return dict(enumerate(_NAMES))[class_int]

    def get_five_card_rank_percentage(self, hand_rank):
        return float(hand_rank) / 7462.0


class PLOEvaluator(Evaluator):
    HAND_LENGTH = 4

    def evaluate(self, hand, board):
        _known(hand)
        _known(board)
        hand, board = array.array("I", hand), array.array("I", board)
        return _result(_evaluate_plo(*_view(hand), *_view(board)))
