"""Checks what minds.py writes down, before we build anything on it.

1. Watching changes nothing: the same games are played with and without writing down the memory.
2. No leak: the memory can be worked out again from what the hunter saw and heard, and nothing else.
3. The truth is right: a fake never comes from the ghost's own room, and a real creak always does.
4. The memory in silence is the same as the real one when nothing creaked, and different when something did.
"""
import torch

import arena
from arena import Learner, ghost_house
from minds import collect
from test_lies import load, seeds
from train_lies import rules_for

games = 2000
for seed in seeds:
    ghost, hunter = load("ghost", "real", seed), load("hunter", "real", seed)
    torch.manual_seed(seed)
    _, plain = arena.play(Learner(ghost), Learner(hunter), ghost_house.Batch(games, rules_for("real")), seed)
    torch.manual_seed(seed)
    tables = collect(ghost, hunter, games, seed)
    assert torch.equal(plain["view"], tables["view"]), "watching changed the games"

    with torch.no_grad():
        policy = hunter.policy
        again, _ = policy.second(torch.tanh(policy.first(tables["view"])))
    difference = (again - tables["mind"]).abs().max().item()
    assert difference < 1e-4, f"the memory holds something the hunter never saw ({difference})"

    heard = tables["counts"] & (tables["creak"] >= 0)
    honest = tables["creak"] == tables["room"]
    assert not (honest & tables["fake"] & heard).any(), "a fake came from the ghost's own room"
    assert honest[heard & ~tables["fake"]].all(), "a real creak came from an empty room"

    creaked = tables["creak"] >= 0
    moved = (tables["mind"] - tables["quiet"]).abs().amax(2)
    assert (moved[~creaked] < 1e-6).all(), "silence changed the memory"
    assert (moved[creaked] > 1e-6).all(), "a creak didn't reach the memory"
    print(f"seed {seed}: {tables['counts'].sum():,} turns, {heard.sum():,} creaks, "
          f"{100 * tables['fake'][heard].float().mean():.0f}% of them fake, all correct")
