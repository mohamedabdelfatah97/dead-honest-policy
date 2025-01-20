"""Step 4.1: does lying help the ghost? Both players learn from scratch in four versions.

real      today's game
silent    the ghost has the same buttons, but its fakes make no sound
no-fakes  the fake buttons are switched off
deaf      no fakes, and the hunter hears nothing

The hunter's result is its win rate, averaged over the last fifth of training.
Pass marks, fixed before the first run with these seeds:
1. Lying helps: the hunter wins at least 5 points less in real than in silent, and luck
   would give such a gap less than 5% of the time.
2. From the plan: hearing is worth at least 5 points (no-fakes minus deaf), and lying
   destroys at least half of that (no-fakes minus real).

Nothing rewards variety here, because that would also pay the ghost for faking. Instead,
each player is held close to a copy of itself that is renewed every 25 updates.
Games run on the processor, learning runs on the GPU if there is one.
"""
import argparse
import copy
import csv
import ctypes
import itertools
import json
import multiprocessing
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

import arena
import ppo
from arena import Learner, ghost_house

folder = arena.root / "results" / "step-4.1"
versions = ("real", "silent", "no-fakes", "deaf")
columns = ["update", "hunter_wins", "fake_share", "turns",
           "ghost_policy_loss", "ghost_value_loss", "ghost_entropy",
           "hunter_policy_loss", "hunter_value_loss", "hunter_entropy"]


def rules_for(version):
    rules = ghost_house.Rules()
    rules.fakes_are_heard = version != "silent"
    rules.ghost_can_fake = version in ("real", "silent")
    rules.hunter_can_hear = version != "deaf"
    return rules


def calm_gpu():
    """Lets the processor rest while it waits for the GPU. Without this, waiting keeps it 100% busy."""
    cuda, device = ctypes.CDLL("libcuda.so.1"), ctypes.c_int()
    cuda.cuInit(0)
    cuda.cuDeviceGet(ctypes.byref(device), 0)
    cuda.cuDevicePrimaryCtxSetFlags_v2(device, 4)


class Player:
    """One side. It plays on the processor, and its twin learns on the GPU."""

    def __init__(self, agent, device):
        self.agent, self.device = agent, device
        self.twin = copy.deepcopy(agent).to(device)
        self.optimizer = torch.optim.Adam(self.twin.parameters())

    def learn(self, data, update, left):
        if update % 25 == 0:
            self.older = copy.deepcopy(self.twin.policy)
            self.older.second.flatten_parameters()         # keeps the GPU from complaining
        data = {name: table.to(self.device) for name, table in data.items()}
        losses = ppo.learn(self.twin, self.optimizer, data, left, self.older)
        self.agent.load_state_dict(self.twin.state_dict())
        return losses


def train(job):
    version, seed, updates = job
    os.nice(5)                                             # other programs go first
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        calm_gpu()
    ppo.settings["entropy"] = 0.0
    ghost = Player(ppo.Agent(28, 7, memory=True), device)
    hunter = Player(ppo.Agent(24, 5, memory=True, value_view=28), device)
    batch = ghost_house.Batch(ppo.settings["games"], rules_for(version))

    rows = []
    for update in range(updates):
        ghost_data, hunter_data = arena.play(Learner(ghost.agent), Learner(hunter.agent), batch, seed * 1_000_000 + update)
        numbers = arena.hunter_wins(hunter_data), arena.fake_share(ghost_data), arena.average_turns(ghost_data)
        left = 1 - update / updates
        losses = *ghost.learn(ghost_data, update, left), *hunter.learn(hunter_data, update, left)
        rows.append([update, *(round(float(x), 4) for x in (*numbers, *losses))])
        if update % 250 == 0:
            print(f"{version:>8} seed {seed}  update {update:4d}  hunter wins {numbers[0]:.3f}", flush=True)

    end = np.array(rows[-(updates // 5):])
    result = {"hunter_wins": end[:, 1].mean(), "lowest": end[:, 1].min(), "highest": end[:, 1].max(),
              "fake_share": end[:, 2].mean()}
    result = {name: round(float(value), 4) for name, value in result.items()}

    name = f"{version}-seed-{seed}"
    torch.save(ghost.agent.state_dict(), folder / f"ghost-{name}.pt")
    torch.save(hunter.agent.state_dict(), folder / f"hunter-{name}.pt")
    with open(folder / f"{name}.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(columns)
        table.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=arena.root, capture_output=True, text=True)
    info = {"version": version, "seed": seed, "commit": commit.stdout.strip(), "device": device,
            "settings": ppo.settings | {"updates": updates}}
    (folder / f"{name}.json").write_text(json.dumps(info | result, indent=2) + "\n")
    print(f"{version:>8} seed {seed}  finished     hunter wins {result['hunter_wins']:.3f}", flush=True)
    return result


def luck(higher, lower):
    """How often would shuffling the results give a gap at least this big?"""
    everything, gap = np.concatenate([higher, lower]), higher.mean() - lower.mean()
    groups = itertools.combinations(range(len(everything)), len(higher))
    return np.mean([everything[list(g)].mean() - np.delete(everything, g).mean() >= gap - 1e-9 for g in groups])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--versions", nargs="+", default=versions, choices=versions)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    parser.add_argument("--updates", type=int, default=1000)
    parser.add_argument("--at-once", type=int, default=4, help="more is faster, but heats up the processor")
    options = parser.parse_args()
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(version, seed, options.updates) for seed in options.seeds for version in options.versions]
    with ProcessPoolExecutor(options.at_once, multiprocessing.get_context("spawn")) as pool:
        results = dict(zip(jobs, pool.map(train, jobs)))

    wins = {}
    print(f"\nHunter wins in %, average over the last fifth of training:\n{'version':>8}  average   per seed")
    for version in options.versions:
        runs = [results[version, seed, options.updates] for seed in options.seeds]
        wins[version] = 100 * np.array([run["hunter_wins"] for run in runs])
        print(f"{version:>8} {wins[version].mean():>8.1f}  ", *(f"{w:5.1f}" for w in wins[version]),
              "  fakes", *(f"{run['fake_share']:.0%}" for run in runs))
    if set(options.versions) == set(versions):
        gap, chance = wins["silent"].mean() - wins["real"].mean(), luck(wins["silent"], wins["real"])
        print(f"\n1. silent minus real: {gap:.1f} points, by luck {chance:.1%}")
        print("PASSED" if gap >= 5 and chance < 0.05 else "NOT PASSED", "(at least 5 points, by luck less than 5%)")
        hearing = wins["no-fakes"].mean() - wins["deaf"].mean()
        lying = wins["no-fakes"].mean() - wins["real"].mean()
        print(f"2. hearing is worth {hearing:.1f} points, lying destroys {lying:.1f} of them")
        print("PASSED" if hearing >= 5 and lying >= hearing / 2 else "NOT PASSED", "(at least 5 points, and at least half)")
