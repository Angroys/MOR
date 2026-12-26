import random

import chess
import mor_ffi

port = mor_ffi.load("chess")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "The rules of chess: legal moves, check and checkmate",
    "license": "GPL-3.0-or-later",
    "url": "https://github.com/niklasf/python-chess",
    "covers": "`Board` from a FEN with `legal_moves`, `push`, `push_uci`, `fen`, `is_check`, `is_checkmate` and `is_stalemate`",
    "limits": "No SAN, PGN, engines, opening books, Chess960 or variants, no `pop` and no draw rules. `push` accepts only "
              "legal moves, and a side may have only one king. `perft` is an extra; the original needs a loop in Python for it.",
}
POSITIONS = [chess.STARTING_FEN, "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
             "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
             "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
             "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
             "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"]


def perft(board, depth):
    if depth == 1:
        return board.legal_moves.count()
    total = 0
    for move in board.legal_moves:
        board.push(move)
        total += perft(board, depth - 1)
        board.pop()
    return total


def describe(module, fen):
    b = module.Board(fen)
    return ([m.uci() for m in b.legal_moves], b.fen(), b.is_check(), b.is_checkmate(), b.is_stalemate(), b.turn, b.ep_square)


def replay(module, fen, moves):
    b = module.Board(fen)
    seen = []
    for m in moves:
        b.push_uci(m)
        seen.append((b.fen(), [x.uci() for x in b.legal_moves], b.is_check()))
    return seen


def random_game(rng, fen, length):
    b, moves = chess.Board(fen), []
    for _ in range(length):
        legal = list(b.legal_moves)
        if not legal:
            break
        moves.append(rng.choice(legal).uci())
        b.push_uci(moves[-1])
    return moves


def random_fen(rng):
    """Pieces anywhere, also where no game would put them."""
    squares = [None] * 64
    names = ["K", "k"] + [rng.choice("PPPPNBRQppppnbrq") for _ in range(rng.randrange(0, 24))]
    if rng.random() < 0.1:
        names.pop(rng.randrange(2))
    for name, at in zip(names, rng.sample(range(64), len(names))):
        squares[at] = name
    if rng.random() < 0.3:
        squares = [None if s in ("K", "k") else s for s in squares]
        for at, name in ((60, "K"), (56, "R"), (63, "R"), (4, "k"), (0, "r"), (7, "r")):
            squares[at] = name
    rows = []
    for r in range(8):
        row, empty = "", 0
        for s in squares[8 * r:8 * r + 8]:
            if s is None:
                empty += 1
            else:
                row += (str(empty) if empty else "") + s
                empty = 0
        rows.append(row + (str(empty) if empty else ""))
    ep = rng.choice(["-", rng.choice("abcdefgh") + rng.choice("36")])
    return f"{'/'.join(rows)} {rng.choice('wb')} {rng.choice(['-', 'KQkq', 'Kq', 'Qk'])} {ep} {rng.randrange(60)} {rng.randrange(1, 90)}"


def cases():
    rng = random.Random(1)
    for fen in POSITIONS:
        yield f"position {fen}", lambda: describe(chess, fen), lambda: describe(port, fen)
        yield f"perft {fen}", lambda: perft(chess.Board(fen), 2), lambda: port.Board(fen).perft(2)
        for i in range(12):
            moves = random_game(rng, fen, 150)
            yield f"game {i} from {fen}", lambda: replay(chess, fen, moves), lambda: replay(port, fen, moves)
    for i in range(1500):
        fen = random_fen(rng)
        yield f"random {fen}", lambda: describe(chess, fen), lambda: describe(port, fen)
        moves = random_game(rng, fen, 3)
        yield f"three moves from {fen}", lambda: replay(chess, fen, moves), lambda: replay(port, fen, moves)
    for fen in ["", "8/8/8/8/8/8/8/8 w - - 0 1", "8/8/8/8/8/8/8/8", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR",
                "8/8/8/8/8/8/8 w", "9/8/8/8/8/8/8/8 w", "44/8/8/8/8/8/8/8 w", "K7/8/8/8/8/8/8/k7 x", "K7/8/8/8/8/8/8/k7 w X",
                "K7/8/8/8/8/8/8/k7 w - e9", "K7/8/8/8/8/8/8/k7 w - - x", "K7/8/8/8/8/8/8/k7 w - - -1",
                "K7/8/8/8/8/8/8/k7 w - - 5 0", "K7/8/8/8/8/8/8/k7 w - - 5 0 9", "KK6/8/8/8/8/8/8/k7 w", "Q~7/K7/8/8/8/8/8/k7 b",
                "~7/8/8/8/8/8/8/8 w", "K7/8/8/8/8/8/8/k7/ w", "/K7/8/8/8/8/8/8/k7 w", "4k2r/8/8/8/8/8/8/4K2R w Hh - 0 1"]:
        yield f"fen {fen!r}", lambda: describe(chess, fen), lambda: describe(port, fen)
    for uci in ["e2e4", "e2e5", "e7e5", "e2", "e2e4q", "z9e4", "e2e2", "0000", "e2e4x"]:
        yield f"move {uci}", lambda: replay(chess, chess.STARTING_FEN, [uci]), lambda: replay(port, chess.STARTING_FEN, [uci])


def benches():
    rng = random.Random(2)
    boards = []
    for fen in POSITIONS:
        b = chess.Board(fen)
        for uci in random_game(rng, fen, 20):
            b.push_uci(uci)
            boards.append(b.fen())
    ours, theirs = [port.Board(f) for f in boards], [chess.Board(f) for f in boards]
    busy = POSITIONS[1]
    game = random_game(rng, chess.STARTING_FEN, 80)

    def play(module):
        b = module.Board()
        for uci in game:
            b.push_uci(uci)
        return b.fen()
    yield (f"Legal moves of {len(boards)} positions", lambda: [[m.uci() for m in b.legal_moves] for b in theirs],
           lambda: [[m.uci() for m in b.legal_moves] for b in ours])
    yield f"Play a game of {len(game)} moves", lambda: play(chess), lambda: play(port)
    yield "Count the 2,039 positions after two moves", lambda: perft(chess.Board(busy), 2), lambda: port.Board(busy).perft(2)
    yield "Read one FEN", lambda: chess.Board(busy).turn, lambda: port.Board(busy).turn
