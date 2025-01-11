"""Step 3.2: does a memory help the hunter? Same training, with and without a GRU.

Pass mark, fixed before the first run: with memory, every seed wins at least 95% of
10,000 new games against Chaser. Whether memory beats no memory is the question,
not a pass mark.

Added after the first run: both kinds of hunter won 100% against Chaser, so that ghost
is too easy to show a difference. We now also train against Chaser with 30% fakes.
"""
import csv
import json
import multiprocessing
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch

import ppo

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "build"))
import ghost_house


def chaser(view, legal, rng, fakes=0.0):
    """Moves towards the hunter. With fakes above 0, that share of turns is a fake creak instead."""
    games = len(view)
    ghost, hunter = view[:, 24:28].argmax(1), view[:, 0:4].argmax(1)
    way = ghost ^ hunter                                  # 0 same room, 1 or 2 neighbour, 3 diagonal
    action = np.where(way == 3, rng.integers(1, 3, games), way)
    fake = 3 + (ghost ^ rng.integers(1, 4, games))        # any room but its own
    action = np.where(rng.random(games) < fakes, fake, action)
    return np.where(legal[:, 1], action, 0).astype(np.int32)   # while gone, only silence


@torch.no_grad()
def play(hunter, batch, seed, rng, fakes):
    """Plays one batch of games and writes down everything the hunter saw and did."""
    games = batch.size()
    batch.reset(seed)
    ghost_view, ghost_legal = np.zeros((games, 28), np.float32), np.zeros((games, 7), bool)
    done = np.zeros(games, bool)
    memory = None                                         # empty at the start of every game
    steps = []
    while not done.all():
        batch.ghost_view(ghost_view)
        batch.ghost_legal(ghost_legal)
        batch.ghost_act(chaser(ghost_view, ghost_legal, rng, fakes))

        view, legal = np.zeros((games, 24), np.float32), np.zeros((games, 5), bool)
        reward, running = np.zeros(games, np.float32), ~done
        batch.hunter_view(view)
        batch.hunter_legal(legal)
        view, legal = torch.from_numpy(view), torch.from_numpy(legal)
        scores, memory = hunter.policy(view[None], memory)
        now = ppo.choices(scores[0], legal)
        action = now.sample()
        batch.hunter_act(action.numpy().astype(np.int32), reward, done)
        steps.append({"view": view, "legal": legal, "action": action, "chance": now.log_prob(action),
                      "reward": torch.from_numpy(reward), "running": torch.from_numpy(running)})
    return {name: torch.stack([step[name] for step in steps]) for name in steps[0]}


def win_rate(data):
    return (data["reward"].sum(0) == 1).float().mean().item()


def train(job):
    fakes, memory, seed = job
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    hunter = ppo.Agent(24, 5, memory)
    optimizer = torch.optim.Adam(hunter.parameters())
    batch = ghost_house.Batch(ppo.settings["games"], ghost_house.Rules())

    rows = []
    for update in range(ppo.settings["updates"]):
        data = play(hunter, batch, seed * 1_000_000 + update, rng, fakes)
        losses = ppo.learn(hunter, optimizer, data, left=1 - update / ppo.settings["updates"])
        turns = data["running"].sum(0).float().mean().item()
        rows.append([update, *(round(float(x), 4) for x in (win_rate(data), turns, *losses))])

    # The real result: 10,000 new games against each ghost.
    test = ghost_house.Batch(10_000, ghost_house.Rules())
    wins = [win_rate(play(hunter, test, 999_000_000 + seed, np.random.default_rng(seed), test_fakes))
            for test_fakes in (0.0, 0.3)]

    ghost = "chaser-with-fakes" if fakes else "chaser"
    name = f"{ghost}-{'memory' if memory else 'no-memory'}-seed-{seed}"
    folder = root / "results" / "step-3.2"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{name}.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(["update", "hunter_wins", "turns", "policy_loss", "value_loss", "entropy"])
        table.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    info = {"trained_against": ghost, "memory": memory, "seed": seed, "commit": commit.stdout.strip(), "settings": ppo.settings,
            "wins_against_chaser": round(wins[0], 4), "wins_against_chaser_with_fakes": round(wins[1], 4)}
    (folder / f"{name}.json").write_text(json.dumps(info, indent=2) + "\n")
    return ghost, memory, seed, wins


if __name__ == "__main__":
    jobs = [(fakes, memory, seed) for fakes in (0.0, 0.3) for memory in (False, True) for seed in (1, 2, 3)]
    print("training 12 hunters at the same time, please wait")
    with ProcessPoolExecutor(12, multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(train, jobs))

    print(f"\n{'trained against':<18} {'hunter':<10} {'seed':>4} {'vs Chaser':>10} {'vs fakes':>9}")
    for ghost, memory, seed, wins in results:
        print(f"{ghost:<18} {'memory' if memory else 'no memory':<10} {seed:>4} {wins[0]:>10.3f} {wins[1]:>9.3f}")
    passed = all(wins[0] >= 0.95 for ghost, memory, _, wins in results if memory and ghost == "chaser")
    print("PASSED" if passed else "NOT PASSED", "(with memory, every seed must win 0.950 against Chaser)")
