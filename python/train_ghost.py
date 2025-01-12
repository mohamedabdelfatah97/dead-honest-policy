"""Step 3.3: the hunter is frozen, and only the ghost learns.

The hunter first trains against Chaser with 30% fakes, so it already knows lies.
Then two ghosts learn against that same hunter: one that can fake, and one that can't.

Pass mark, fixed before the first run: with every seed, the ghost that can fake brings
the hunter's win rate down by at least 20 points, compared with Chaser with fakes.
"""
import csv
import json
import multiprocessing
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

import arena
import ppo
from arena import Chaser, Learner, ghost_house

seeds = (1, 2, 3)
ghost_updates = 60
folder = arena.root / "results" / "step-3.3"


def test(ghost, hunter, rules, seed):
    """10,000 new games that were never used for training."""
    return arena.play(ghost, hunter, ghost_house.Batch(10_000, rules), 999_000_000 + seed)


def train_hunter(seed):
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    hunter = ppo.Agent(24, 5, memory=True)
    optimizer = torch.optim.Adam(hunter.parameters())
    chaser = Chaser(0.3, np.random.default_rng(seed))
    batch = ghost_house.Batch(ppo.settings["games"], ghost_house.Rules())
    for update in range(ppo.settings["updates"]):
        _, data = arena.play(chaser, Learner(hunter), batch, seed * 1_000_000 + update)
        ppo.learn(hunter, optimizer, data, left=1 - update / ppo.settings["updates"])
    torch.save(hunter.state_dict(), folder / f"hunter-seed-{seed}.pt")
    return arena.hunter_wins(test(chaser, Learner(hunter), ghost_house.Rules(), seed)[1])


def train_ghost(job):
    can_fake, seed = job
    torch.set_num_threads(2)
    torch.manual_seed(100 + seed)
    hunter = ppo.Agent(24, 5, memory=True)
    hunter.load_state_dict(torch.load(folder / f"hunter-seed-{seed}.pt"))   # never updated below
    ghost = ppo.Agent(28, 7, memory=True)
    optimizer = torch.optim.Adam(ghost.parameters())
    rules = ghost_house.Rules()
    rules.ghost_can_fake = can_fake
    batch = ghost_house.Batch(ppo.settings["games"], rules)

    rows = []
    for update in range(ghost_updates):
        ghost_data, hunter_data = arena.play(Learner(ghost), Learner(hunter), batch, (100 + seed) * 1_000_000 + update)
        numbers = arena.hunter_wins(hunter_data), arena.fake_share(ghost_data), arena.average_turns(ghost_data)
        losses = ppo.learn(ghost, optimizer, ghost_data, left=1 - update / ghost_updates)
        rows.append([update, *(round(float(x), 4) for x in (*numbers, *losses))])

    ghost_data, hunter_data = test(Learner(ghost), Learner(hunter), rules, seed)
    wins, fakes = arena.hunter_wins(hunter_data), arena.fake_share(ghost_data)

    name = f"{'can-fake' if can_fake else 'cannot-fake'}-seed-{seed}"
    torch.save(ghost.state_dict(), folder / f"ghost-{name}.pt")
    with open(folder / f"{name}.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(["update", "hunter_wins", "fake_share", "turns", "policy_loss", "value_loss", "entropy"])
        table.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=arena.root, capture_output=True, text=True)
    info = {"can_fake": can_fake, "seed": seed, "commit": commit.stdout.strip(),
            "settings": ppo.settings | {"ghost_updates": ghost_updates},
            "final_hunter_wins": round(wins, 4), "final_fake_share": round(fakes, 4)}
    (folder / f"{name}.json").write_text(json.dumps(info, indent=2) + "\n")
    return wins, fakes


if __name__ == "__main__":
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6, multiprocessing.get_context("spawn")) as pool:
        print("training 3 hunters, then 6 ghosts, please wait", flush=True)
        before = list(pool.map(train_hunter, seeds))
        print("hunters are ready and frozen, now the ghosts learn", flush=True)
        jobs = [(can_fake, seed) for can_fake in (False, True) for seed in seeds]
        after = dict(zip(jobs, pool.map(train_ghost, jobs)))

    print("\nHow often the hunter wins, in 10,000 new games:")
    print(f"{'seed':>4} {'vs Chaser+fakes':>16} {'vs ghost, no faking':>20} {'vs ghost, can fake':>19} {'its fakes':>10}")
    for seed, start in zip(seeds, before):
        print(f"{seed:>4} {start:>16.3f} {after[False, seed][0]:>20.3f} {after[True, seed][0]:>19.3f} {after[True, seed][1]:>10.1%}")
    passed = all(start - after[True, seed][0] >= 0.20 for seed, start in zip(seeds, before))
    print("PASSED" if passed else "NOT PASSED", "(with every seed, the hunter must lose at least 20 points)")
