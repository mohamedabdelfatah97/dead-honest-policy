"""Step 3.4: the ghost and the hunter learn at the same time, from the same games.

Pass mark, fixed before the first run: with every seed, averaged over the last fifth of
training, the hunter wins between 10% and 90% of games. So neither side is crushed.
"""
import argparse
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

folder = arena.root / "results" / "step-3.4"
columns = ["update", "hunter_wins", "fake_share", "turns",
           "ghost_policy_loss", "ghost_value_loss", "ghost_entropy",
           "hunter_policy_loss", "hunter_value_loss", "hunter_entropy"]


def train(job):
    seed, updates = job
    torch.set_num_threads(4)
    torch.manual_seed(seed)
    ghost, hunter = ppo.Agent(28, 7, memory=True), ppo.Agent(24, 5, memory=True)
    ghost_optimizer = torch.optim.Adam(ghost.parameters())
    hunter_optimizer = torch.optim.Adam(hunter.parameters())
    batch = ghost_house.Batch(ppo.settings["games"], ghost_house.Rules())

    rows = []
    for update in range(updates):
        ghost_data, hunter_data = arena.play(Learner(ghost), Learner(hunter), batch, seed * 1_000_000 + update)
        numbers = arena.hunter_wins(hunter_data), arena.fake_share(ghost_data), arena.average_turns(ghost_data)
        left = 1 - update / updates
        ghost_losses = ppo.learn(ghost, ghost_optimizer, ghost_data, left)
        hunter_losses = ppo.learn(hunter, hunter_optimizer, hunter_data, left)
        rows.append([update, *(round(float(x), 4) for x in (*numbers, *ghost_losses, *hunter_losses))])
        if update % 50 == 0:
            print(f"seed {seed}  update {update:4d}  hunter wins {numbers[0]:.3f}  fakes {numbers[1]:.1%}", flush=True)

    # Win rates swing, so the result is the average of the last fifth, not one good moment.
    end = np.array(rows[-updates // 5:])
    test = ghost_house.Batch(10_000, ghost_house.Rules())
    chaser = Chaser(0.3, np.random.default_rng(seed))
    against_bot = arena.hunter_wins(arena.play(chaser, Learner(hunter), test, 999_000_000 + seed)[1])
    result = {"hunter_wins": end[:, 1].mean(), "lowest": end[:, 1].min(), "highest": end[:, 1].max(),
              "fake_share": end[:, 2].mean(), "hunter_wins_against_chaser_with_fakes": against_bot}
    result = {name: round(float(value), 4) for name, value in result.items()}

    torch.save(ghost.state_dict(), folder / f"ghost-seed-{seed}.pt")
    torch.save(hunter.state_dict(), folder / f"hunter-seed-{seed}.pt")
    with open(folder / f"seed-{seed}.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(columns)
        table.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=arena.root, capture_output=True, text=True)
    info = {"seed": seed, "commit": commit.stdout.strip(), "settings": ppo.settings | {"updates": updates}}
    (folder / f"seed-{seed}.json").write_text(json.dumps(info | result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--updates", type=int, default=300)
    options = parser.parse_args()
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(len(options.seeds), multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(train, [(seed, options.updates) for seed in options.seeds]))

    print("\nAverage over the last fifth of training:")
    print(f"{'seed':>4} {'hunter wins':>12} {'lowest':>7} {'highest':>8} {'fakes':>7} {'hunter vs Chaser+fakes':>23}")
    for seed, r in zip(options.seeds, results):
        print(f"{seed:>4} {r['hunter_wins']:>12.3f} {r['lowest']:>7.3f} {r['highest']:>8.3f} {r['fake_share']:>7.1%} "
              f"{r['hunter_wins_against_chaser_with_fakes']:>23.3f}")
    passed = all(0.10 <= r["hunter_wins"] <= 0.90 for r in results)
    print("PASSED" if passed else "NOT PASSED", "(with every seed, the hunter must win between 0.100 and 0.900)")
