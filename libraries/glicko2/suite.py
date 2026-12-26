import random

import glicko2
import mor_ffi

port = mor_ffi.load("glicko2")

LIBRARY = {
    "topic": "algorithms",
    "purpose": "Glicko-2 ratings for players of a game",
    "license": "MIT",
    "url": "https://github.com/deepy/glicko2",
    "covers": "the whole `Player` class",
    "limits": "Results agree to 11 digits, because the last bits of `exp` and `log` differ. After an error the player "
              "keeps the old values, while the original may already have changed the volatility.",
}
TOLERANCE = 1e-11


def play(module, start, periods, tau=0.5):
    p = module.Player(*start)
    p._tau = tau
    seen = []
    for period in periods:
        if period is None:
            p.did_not_compete()
        else:
            p.update_player(*period)
        seen.append((p.rating, p.rd, p.vol))
    return seen


def period(rng, n):
    return ([rng.uniform(800, 2800) for _ in range(n)], [rng.uniform(30, 350) for _ in range(n)],
            [rng.choice([0, 0.5, 1]) for _ in range(n)])


def cases():
    paper = [([1400, 1550, 1700], [30, 100, 300], [1, 0, 0])]
    yield "paper", lambda: play(glicko2, (1500, 200, 0.06), paper), lambda: play(port, (1500, 200, 0.06), paper)
    yield "defaults", lambda: play(glicko2, (), paper), lambda: play(port, (), paper)
    rng = random.Random(1)
    for i in range(150):
        start = (rng.uniform(800, 2800), rng.uniform(30, 350), rng.uniform(0.03, 0.2))
        periods = [period(rng, rng.randrange(1, 12)) if rng.random() < 0.9 else None for _ in range(rng.randrange(1, 8))]
        tau = rng.choice([0.2, 0.5, 1.2])
        yield f"season {i}", lambda: play(glicko2, start, periods, tau), lambda: play(port, start, periods, tau)
    upset = [([2900] * 5, [30] * 5, [1] * 5)]
    yield "upsets", lambda: play(glicko2, (1000, 50, 0.06), upset), lambda: play(port, (1000, 50, 0.06), upset)
    for bad in [([], [], []), ([1500], [], [1]), ([1500], [50], []), ([1500], [50, 60], [1, 0]), (["a"], [1], [1])]:
        yield f"lists {bad}", lambda: play(glicko2, (), [bad]), lambda: play(port, (), [bad])
    yield "no volatility", lambda: play(glicko2, (1500, 200, 0), paper), lambda: play(port, (1500, 200, 0), paper)
    far = [([900000], [30], [1])]
    yield "far away", lambda: play(glicko2, (), far), lambda: play(port, (), far)


def benches():
    rng = random.Random(2)
    typical = [period(rng, 10) for _ in range(100)]
    single = [period(rng, 1) for _ in range(200)]
    long = [period(rng, 2000)]
    yield ("100 rating periods with 10 games", lambda: play(glicko2, (), typical), lambda: play(port, (), typical))
    yield ("200 periods with one game", lambda: play(glicko2, (), single), lambda: play(port, (), single))
    yield ("One period with 2,000 games", lambda: play(glicko2, (), long), lambda: play(port, (), long))
