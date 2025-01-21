"""Step 4.2: how do the lies work, and how strong are the players? Uses the players from step 4.1.

Part 1 changes the ghost's fakes while playing. Nobody learns anything.
  normal        as trained
  muted         its fakes make no sound, but still cost the turn
  random rooms  it fakes at the same moments, but in any room other than its own
Each ghost meets two kinds of hunters:
  trusting      trained without fakes, so they believe every creak (all of them, averaged)
  suspicious    the hunter it was trained with

Part 2 trains 4 new opponents against each frozen player, only to beat it. The worst result
is what that player is really worth. With perfect players, the two worst results add up to 100.

Pass marks, fixed before the first run with these players, both against trusting hunters:
1. The lies fool someone: muting them gives the hunter at least 5 points more on average,
   and more against every ghost.
2. The ghost chooses where to lie: random rooms give the hunter at least 3 points more on
   average, and more against every ghost.
Part 2 has no mark. It tells us how careful we must be with our conclusions.
"""
import argparse
import copy
import json
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

import arena
import ppo
from arena import Learner, ghost_house
from train_lies import calm_gpu, folder as players_folder, rules_for

folder = arena.root / "results" / "step-4.2"
seeds = (1, 2, 3, 4, 5)
changes = ("normal", "muted", "random rooms")


def load(side, version, seed):
    """A trained player from step 4.1. Only its policy is needed, because it doesn't learn any more."""
    agent = ppo.Agent(28, 7, memory=True) if side == "ghost" else ppo.Agent(24, 5, memory=True, value_view=28)
    agent.load_state_dict(torch.load(players_folder / f"{side}-{version}-seed-{seed}.pt"))
    return agent


class RandomRooms(Learner):
    """The same ghost, but every fake goes to a random room other than its own."""

    def act(self, view, legal):
        action, chance = super().act(view, legal)
        allowed = legal[:, 3:].float() + ~legal[:, 1:2]    # while it's gone, the draw isn't used
        room = 3 + torch.multinomial(allowed, 1)[:, 0]
        return torch.where(action >= 3, room, action), chance


def change_fakes(seed):
    os.nice(5)
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    ghost = load("ghost", "real", seed)
    hunters = {"trusting": [load("hunter", "no-fakes", other) for other in seeds],
               "suspicious": [load("hunter", "real", seed)]}
    result = {}
    for kind, group in hunters.items():
        for change in changes:
            player = RandomRooms(ghost) if change == "random rooms" else Learner(ghost)
            batch = ghost_house.Batch(10_000, rules_for("silent" if change == "muted" else "real"))
            wins = [arena.hunter_wins(arena.play(player, Learner(hunter), batch, 999_000_000 + number)[1])
                    for number, hunter in enumerate(group)]
            result[f"{kind}, {change}"] = round(100 * float(np.mean(wins)), 2)
    return result


def attack(job):
    """Trains one new opponent against a frozen player. Returns how often the frozen player still wins."""
    version, side, seed, attempt, updates = job
    os.nice(5)
    torch.set_num_threads(1)
    torch.manual_seed(1000 + attempt)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        calm_gpu()
    ppo.settings["entropy"] = 0.02
    frozen = Learner(load(side, version, seed))
    agent = ppo.Agent(24, 5, memory=True) if side == "ghost" else ppo.Agent(28, 7, memory=True)
    twin = copy.deepcopy(agent).to(device)
    optimizer = torch.optim.Adam(twin.parameters())
    ghost, hunter = (frozen, Learner(agent)) if side == "ghost" else (Learner(agent), frozen)
    batch = ghost_house.Batch(ppo.settings["games"], rules_for(version))
    for update in range(updates):
        ghost_data, hunter_data = arena.play(ghost, hunter, batch, (1000 + attempt) * 1_000_000 + update)
        data = hunter_data if side == "ghost" else ghost_data
        ppo.learn(twin, optimizer, {name: table.to(device) for name, table in data.items()}, left=1 - update / updates)
        agent.load_state_dict(twin.state_dict())
    test = ghost_house.Batch(10_000, rules_for(version))
    wins = 100 * arena.hunter_wins(arena.play(ghost, hunter, test, 999_000_000)[1])
    return round(100 - wins if side == "ghost" else wins, 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--updates", type=int, default=100, help="how long each new opponent trains")
    parser.add_argument("--at-once", type=int, default=4, help="more is faster, but heats up the processor")
    options = parser.parse_args()
    folder.mkdir(parents=True, exist_ok=True)
    attacked = [(version, side, seed) for version in ("real", "silent") for side in ("ghost", "hunter") for seed in seeds]
    jobs = [(*player, attempt, options.updates) for player in attacked for attempt in range(4)]

    with ProcessPoolExecutor(options.at_once, multiprocessing.get_context("spawn")) as pool:
        rows = list(pool.map(change_fakes, seeds))
        print("Part 1. Hunter wins in %, average and per ghost:")
        table = {name: np.array([row[name] for row in rows]) for name in rows[0]}
        for name, wins in table.items():
            print(f"{name:>26} {wins.mean():>6.1f}  ", *(f"{w:5.1f}" for w in wins))
        for number, change, needed in ((1, "muted", 5), (2, "random rooms", 3)):
            gain = table[f"trusting, {change}"] - table["trusting, normal"]
            print(f"{number}. {change}: {gain.mean():+.1f} points for the hunter,",
                  "PASSED" if gain.mean() >= needed and (gain > 0).all() else "NOT PASSED",
                  f"(at least {needed}, and more against every ghost)")
        gain = table["suspicious, random rooms"] - table["suspicious, normal"]
        print(f"   random rooms against its own hunter: {gain.mean():+.1f} points for the hunter, no mark")

        print(f"\nPart 2. {len(jobs)} new opponents are training, please wait", flush=True)
        results = list(pool.map(attack, jobs))

    tries = {player: results[4 * i:4 * i + 4] for i, player in enumerate(attacked)}
    print("Wins of each frozen player in %, worst of 4 opponents:")
    for version in ("real", "silent"):
        worst = {side: [min(tries[version, side, seed]) for seed in seeds] for side in ("ghost", "hunter")}
        for side in worst:
            print(f"{version:>8} {side:>7} {np.mean(worst[side]):>6.1f}  ", *(f"{w:5.1f}" for w in worst[side]))
        print(f"{version:>8} missing {100 - np.mean(worst['ghost']) - np.mean(worst['hunter']):>6.1f}  (0 would be perfect)")
    info = {"updates": options.updates, "hunter_wins_per_ghost": {name: list(wins) for name, wins in table.items()},
            "frozen_player_wins": {" ".join(map(str, player)): numbers for player, numbers in tries.items()}}
    (folder / "tests.json").write_text(json.dumps(info, indent=2) + "\n")
