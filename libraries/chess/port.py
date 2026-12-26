"""chess in Blood: a `Board` with legal moves, `push`, `fen` and `perft`."""
import array
import re

import mor_ffi

_lib = mor_ffi.Library("chess")
_parse = _lib.scalar("chess_parse", "[u8] [u8] bool u64 mut[u64]")
_legal = _lib.scalar("chess_legal_moves", "[u64] mut[u32]")
_play = _lib.scalar("chess_play", "mut[u64] u32")
_status = _lib.scalar("chess_status", "[u64]", "u64")
_perft = _lib.scalar("chess_perft", "[u64] u64", "u64")
_fen = _lib.scalar("chess_fen", "[u64] mut[u8]")
_view = mor_ffi.view

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
SQUARE_NAMES = [f + r for r in "12345678" for f in "abcdefgh"]
WHITE, BLACK = True, False
_CASTLING = re.compile(r"^(?:-|[KQABCDEFGH]{0,2}[kqabcdefgh]{0,2})\Z")
_PIECES = [None, "p", "n", "b", "r", "q", "k"]


class Move:
    __slots__ = ("from_square", "to_square", "promotion")

    def __init__(self, from_square, to_square, promotion=None):
        self.from_square, self.to_square, self.promotion = from_square, to_square, promotion

    @classmethod
    def from_uci(cls, uci):
        if uci == "0000" or "@" in uci:
            raise mor_ffi.Unsupported("null moves and drops")
        if not 4 <= len(uci) <= 5:
            raise ValueError(f"expected uci string to be of length 4 or 5: {uci!r}")
        try:
            a, b = SQUARE_NAMES.index(uci[:2]), SQUARE_NAMES.index(uci[2:4])
            promotion = _PIECES.index(uci[4]) if len(uci) == 5 else None
        except ValueError:
            raise ValueError(f"invalid uci: {uci!r}") from None
        if a == b and a:
            raise ValueError(f"invalid uci (use 0000 for null moves): {uci!r}")
        return cls(a, b, promotion)

    def uci(self):
        text = SQUARE_NAMES[self.from_square] + SQUARE_NAMES[self.to_square]
        return text + _PIECES[self.promotion] if self.promotion else text

    __str__ = uci

    def __eq__(self, other):
        return isinstance(other, Move) and (self.from_square, self.to_square, self.promotion) == \
            (other.from_square, other.to_square, other.promotion)

    def __hash__(self):
        return hash((self.from_square, self.to_square, self.promotion))

    def __repr__(self):
        return f"Move.from_uci({self.uci()!r})"


class Board:
    def __init__(self, fen=STARTING_FEN, *, chess960=False):
        if chess960 or fen is None:
            raise mor_ffi.Unsupported("Chess960 and boards without a FEN")
        self.set_fen(fen)

    def set_fen(self, fen):
        parts = fen.split()
        if not parts:
            raise ValueError("empty fen")
        if len(parts) > 6:
            raise ValueError(f"fen string has more parts than expected: {fen!r}")
        pieces, turn, castling, ep, half, full = parts + ["", "w", "-", "-", "0", "1"][len(parts):]
        if turn not in ("w", "b"):
            raise ValueError(f"expected 'w' or 'b' for turn part of fen: {fen!r}")
        if not _CASTLING.match(castling):
            raise ValueError(f"invalid castling part in fen: {fen!r}")
        square = 0 if ep == "-" else SQUARE_NAMES.index(ep)
        half, full = int(half), int(full)
        if half < 0 or full < 0:
            raise ValueError(f"the clocks cannot be negative: {fen!r}")
        if not pieces.isascii():
            raise mor_ffi.Unsupported("a FEN with characters outside ASCII")
        state = array.array("Q", bytes(88))
        pieces, castling = pieces.encode(), castling.encode()
        code = _parse(pieces, len(pieces), castling, len(castling), turn == "w", square, *_view(state))
        if code < 0:
            mor_ffi.refuse("chess_parse", code)
        self._state, self.halfmove_clock, self.fullmove_number = state, half, max(full, 1)

    turn = property(lambda self: self._state[10] == 1)
    ep_square = property(lambda self: self._state[9] or None)

    @property
    def legal_moves(self):
        out = array.array("I", bytes(4 * 256))
        n = _legal(*_view(self._state), *_view(out))
        if n > len(out):
            out = array.array("I", bytes(4 * n))
            _legal(*_view(self._state), *_view(out))
        return [Move(m & 63, m >> 6 & 63, m >> 12 or None) for m in out[:n]]

    def is_check(self):
        return _status(*_view(self._state)) & 1 == 1

    def is_checkmate(self):
        return _status(*_view(self._state)) & 3 == 3

    def is_stalemate(self):
        return _status(*_view(self._state)) & 3 == 2

    def push(self, move):
        """Only legal moves. The original does not check."""
        code = _play(*_view(self._state), move.from_square | move.to_square << 6 | (move.promotion or 0) << 12)
        if code < 0:
            raise mor_ffi.Unsupported(f"{move} is not legal here")
        self.halfmove_clock = 0 if code == 2 else self.halfmove_clock + 1
        self.fullmove_number += self.turn

    def push_uci(self, uci):
        move = Move.from_uci(uci)
        try:
            self.push(move)
        except mor_ffi.Unsupported:
            raise ValueError(f"illegal uci: {uci!r} in {self.fen()}") from None
        return move

    def copy(self):
        other = object.__new__(Board)
        other._state = self._state[:]
        other.halfmove_clock, other.fullmove_number = self.halfmove_clock, self.fullmove_number
        return other

    def fen(self):
        out = array.array("B", bytes(100))
        n = _fen(*_view(self._state), *_view(out))
        ep = SQUARE_NAMES[self.ep_square] if self.ep_square and _status(*_view(self._state)) & 4 else "-"
        return f"{out[:n].tobytes().decode()} {ep} {self.halfmove_clock} {self.fullmove_number}"

    def perft(self, depth):
        """Not in the original: the number of positions after `depth` moves."""
        if not 0 <= depth <= 20:
            raise ValueError("the depth must be between 0 and 20")
        return _perft(*_view(self._state), depth)

    def __repr__(self):
        return f"Board({self.fen()!r})"
