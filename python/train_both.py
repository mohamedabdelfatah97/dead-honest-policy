"""Steps 3.4 and 3.5: the ghost and the hunter learn at the same time.

Step 3.4 (--old-games 0): both learn only from games against each other.
Step 3.5 (the default): each side plays half of its games against an older copy of its
opponent, so it can't forget how to beat it. A copy of both is kept every 10 updates.

Pass marks, fixed before the first run of each step:
3.4: with every seed, averaged over the last fifth of training, the hunter wins 10% to 90%.
3.5: the same, and the swings (highest minus lowest win rate) are smaller than in step 3.4,
     averaged over the seeds.

Every attempt at step 3.5, 3 seeds each. The swing in step 3.4 was 0.363.
    512 old games                         swing 0.449  not passed
    512 old games, learning rate 0.0003   swing 0.416  not passed
    1024 old games                        swing 0.338  passed, but only just
"""
import argparse
import copy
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

results_folder = arena.root / "results"
columns = ["update", "hunter_wins", "fake_share", "turns",
           "ghost_policy_loss", "ghost_value_loss", "ghost_entropy",
           "hunter_policy_loss", "hunter_value_loss", "hunter_entropy"]


def join(first, second):
    """Puts two batches of games side by side. The shorter one gets empty turns at the end."""
    turns = max(len(first["running"]), len(second["running"]))
    joined = {}
    for name in first:
        parts = []
        for data in (first[name], second[name]):
            missing = turns - len(data)
            # Empty turns aren't running, so they don't count. "legal" must not be all False.
            empty = torch.full((missing, *data.shape[1:]), name == "legal", dtype=data.dtype)
            parts.append(torch.cat([data, empty]))
        joined[name] = torch.cat(parts, dim=1)
    return joined


def train(job):
    seed, updates, old_games, learning_rate, folder = job
    ppo.settings["learning_rate"] = learning_rate
    torch.set_num_threads(4)
    torch.manual_seed(seed)
    ghost, hunter = ppo.Agent(28, 7, memory=True), ppo.Agent(24, 5, memory=True)
    ghost_optimizer = torch.optim.Adam(ghost.parameters())
    hunter_optimizer = torch.optim.Adam(hunter.parameters())
    batch = ghost_house.Batch(ppo.settings["games"] - old_games, ghost_house.Rules())
    old_batch = ghost_house.Batch(old_games, ghost_house.Rules())
    old_ghosts, old_hunters = [], []
    pick = np.random.default_rng(seed)

    rows = []
    for update in range(updates):
        ghost_data, hunter_data = arena.play(Learner(ghost), Learner(hunter), batch, seed * 1_000_000 + update)
        numbers = arena.hunter_wins(hunter_data), arena.fake_share(ghost_data), arena.average_turns(ghost_data)
        if old_games:
            if update % 10 == 0:
                old_ghosts.append(copy.deepcopy(ghost))
                old_hunters.append(copy.deepcopy(hunter))
            old_ghost, old_hunter = pick.choice(len(old_ghosts), 2)
            number = seed * 1_000_000 + 500_000 + 2 * update
            _, more = arena.play(Learner(old_ghosts[old_ghost]), Learner(hunter), old_batch, number)
            hunter_data = join(hunter_data, more)
            more, _ = arena.play(Learner(ghost), Learner(old_hunters[old_hunter]), old_batch, number + 1)
            ghost_data = join(ghost_data, more)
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
    info = {"seed": seed, "commit": commit.stdout.strip(), "settings": ppo.settings | {"updates": updates, "old_games": old_games}}
    (folder / f"seed-{seed}.json").write_text(json.dumps(info | result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--updates", type=int, default=300)
    parser.add_argument("--old-games", type=int, default=1024)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    options = parser.parse_args()
    folder = results_folder / "step-3.4"
    if options.old_games:
        folder = results_folder / "step-3.5" / f"old-games-{options.old_games}-learning-rate-{options.learning_rate}"
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(len(options.seeds), multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(train, [(seed, options.updates, options.old_games, options.learning_rate, folder) for seed in options.seeds]))

    print("\nAverage over the last fifth of training:")
    print(f"{'seed':>4} {'hunter wins':>12} {'lowest':>7} {'highest':>8} {'fakes':>7} {'hunter vs Chaser+fakes':>23}")
    for seed, r in zip(options.seeds, results):
        print(f"{seed:>4} {r['hunter_wins']:>12.3f} {r['lowest']:>7.3f} {r['highest']:>8.3f} {r['fake_share']:>7.1%} "
              f"{r['hunter_wins_against_chaser_with_fakes']:>23.3f}")
    passed = all(0.10 <= r["hunter_wins"] <= 0.90 for r in results)
    print("PASSED" if passed else "NOT PASSED", "(with every seed, the hunter must win between 0.100 and 0.900)")
    if options.old_games:
        before = [json.loads((results_folder / "step-3.4" / f"seed-{seed}.json").read_text()) for seed in options.seeds]
        old_swing, new_swing = (np.mean([r["highest"] - r["lowest"] for r in runs]) for runs in (before, results))
        print(f"average swing: {old_swing:.3f} in step 3.4, {new_swing:.3f} now")
        print("PASSED" if new_swing < old_swing else "NOT PASSED", "(the swing must be smaller than in step 3.4)")
