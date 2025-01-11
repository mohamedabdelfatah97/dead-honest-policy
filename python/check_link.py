"""Plays Random against Random from Python. The numbers must match the C++ ones."""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "build"))
import ghost_house


def random_legal(legal, rng):
    """One random allowed action per game: give each action a random score, block the illegal ones."""
    scores = rng.random(legal.shape)
    scores[~legal] = -1
    return scores.argmax(axis=1).astype(np.int32)


def play(games, seed):
    """Plays all games to the end. Returns every game's reward and number of turns."""
    rng = np.random.default_rng(seed)
    batch = ghost_house.Batch(games, ghost_house.Rules())
    batch.reset(seed)

    ghost_view = np.zeros((games, 28), np.float32)
    hunter_view = np.zeros((games, 24), np.float32)
    ghost_legal = np.zeros((games, 7), bool)
    hunter_legal = np.zeros((games, 5), bool)
    reward = np.zeros(games, np.float32)
    done = np.zeros(games, bool)
    total = np.zeros(games)
    turns = np.zeros(games)

    while not done.all():
        turns += ~done
        batch.ghost_view(ghost_view)
        batch.ghost_legal(ghost_legal)
        batch.ghost_act(random_legal(ghost_legal, rng))
        batch.hunter_view(hunter_view)
        batch.hunter_legal(hunter_legal)
        batch.hunter_act(random_legal(hunter_legal, rng), reward, done)
        total += reward
    return total, turns


start = time.perf_counter()
total, turns = play(100_000, seed=1)
seconds = time.perf_counter() - start

wins = (total == 1).mean()
print(f"hunter wins:   {wins:.3f}  (plan 0.040)")
print(f"average turns: {turns.mean():.2f}  (plan 14.46)")
print(f"speed:         {turns.sum() / seconds / 1e6:.1f} million turns per second")

assert set(np.unique(total)) == {-1, 1}, "every game must end with exactly one winner"
assert abs(wins - 0.040) <= 0.005, "win rate doesn't match"

again, _ = play(1000, seed=7)
same, _ = play(1000, seed=7)
assert (again == same).all(), "the same seed must give the same games"

try:
    ghost_house.Batch(1, ghost_house.Rules()).ghost_act(np.array([9], np.int32))
except ValueError:
    pass
else:
    raise AssertionError("an illegal action must stop with an error")

print("link works")
