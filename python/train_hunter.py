"""Step 3.1: a hunter without memory learns to play against the Honest ghost, with PPO.

Pass mark, fixed before the first run: with each of 3 seeds, the trained hunter wins
at least 80% of 10,000 new games. Random play wins 4%, and the Lighter bot 83%.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "build"))
import ghost_house

settings = {
    "updates": 200,          # how often we learn
    "games": 2048,           # games played before each update
    "learning_rate": 0.001,  # falls to a tenth of this
    "clip": 0.2,             # how far one update may change the policy
    "passes": 3,             # how often each batch of games is reused
    "parts": 4,              # each pass is split into this many steps
    "gamma": 1.0,            # a win counts the same whenever it comes
    "gae_lambda": 0.95,      # balances noise and bias when judging actions
    "entropy": 0.02,         # bonus for trying different things, falls to a quarter
    "max_gradient": 0.5,     # prevents sudden jumps
}


class Hunter(nn.Module):
    """Two small networks: the policy chooses, the value network guesses how the game will end."""

    def __init__(self):
        super().__init__()
        self.policy = nn.Sequential(nn.Linear(24, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 5))
        self.value = nn.Sequential(nn.Linear(24, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 1))

    def choices(self, view, legal):
        """The chance of each action. Illegal ones get a score of minus infinity, so chance 0."""
        scores = self.policy(view).masked_fill(~legal, -torch.inf)
        return torch.distributions.Categorical(logits=scores)


def honest_ghost(legal, rng):
    """Stays silent or moves, equally likely. Never fakes."""
    scores = rng.random((len(legal), 3))
    scores[~legal[:, :3]] = -1
    return scores.argmax(axis=1).astype(np.int32)


@torch.no_grad()
def play(hunter, batch, seed, rng):
    """Plays one batch of games and writes down everything the hunter saw and did."""
    games = batch.size()
    batch.reset(seed)
    ghost_legal = np.zeros((games, 7), bool)
    done = np.zeros(games, bool)
    steps = []
    while not done.all():
        batch.ghost_legal(ghost_legal)
        batch.ghost_act(honest_ghost(ghost_legal, rng))

        view = np.zeros((games, 24), np.float32)
        legal = np.zeros((games, 5), bool)
        reward = np.zeros(games, np.float32)
        running = ~done                       # finished games don't count
        batch.hunter_view(view)
        batch.hunter_legal(legal)
        view, legal = torch.from_numpy(view), torch.from_numpy(legal)
        choices = hunter.choices(view, legal)
        action = choices.sample()
        batch.hunter_act(action.numpy().astype(np.int32), reward, done)

        steps.append({
            "view": view, "legal": legal, "action": action, "chance": choices.log_prob(action),
            "value": hunter.value(view).squeeze(1), "reward": torch.from_numpy(reward),
            "running": torch.from_numpy(running),
        })
    return {name: torch.stack([step[name] for step in steps]) for name in steps[0]}   # turn x game


def judge(data):
    """GAE: was each action better or worse than the value network expected?"""
    gamma, lam = settings["gamma"], settings["gae_lambda"]
    turns = len(data["value"])
    advantage = torch.zeros_like(data["value"])
    later = torch.zeros_like(data["value"][0])
    next_value = torch.zeros_like(later)
    for t in reversed(range(turns)):
        running = data["running"][t].float()
        surprise = data["reward"][t] + gamma * next_value - data["value"][t]
        later = running * (surprise + gamma * lam * later)
        next_value = running * data["value"][t]
        advantage[t] = later
    return advantage, advantage + data["value"]


def learn(hunter, optimizer, data, entropy_bonus):
    """One PPO update: make good actions more likely, but only in small, safe steps."""
    advantage, target = judge(data)
    keep = data["running"]
    data = {name: values[keep] for name, values in data.items()}   # leave out finished games
    advantage, target = advantage[keep], target[keep]
    advantage = (advantage - advantage.mean()) / (advantage.std() + 1e-8)

    log = []
    for _ in range(settings["passes"]):
        for part in torch.randperm(len(target)).chunk(settings["parts"]):
            choices = hunter.choices(data["view"][part], data["legal"][part])
            change = (choices.log_prob(data["action"][part]) - data["chance"][part]).exp()
            small = change.clamp(1 - settings["clip"], 1 + settings["clip"])
            policy_loss = -torch.min(change * advantage[part], small * advantage[part]).mean()
            value_loss = (hunter.value(data["view"][part]).squeeze(1) - target[part]).square().mean()
            entropy = choices.entropy().mean()

            optimizer.zero_grad()
            (policy_loss + 0.5 * value_loss - entropy_bonus * entropy).backward()
            nn.utils.clip_grad_norm_(hunter.parameters(), settings["max_gradient"])
            optimizer.step()
            log.append([policy_loss.item(), value_loss.item(), entropy.item()])
    return np.mean(log, axis=0)


def score(data):
    """Hunter's win rate and average number of turns."""
    return (data["reward"].sum(0) == 1).float().mean().item(), data["running"].sum(0).float().mean().item()


def train(seed):
    torch.set_num_threads(4)     # the network is tiny, more threads don't help
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    hunter = Hunter()
    optimizer = torch.optim.Adam(hunter.parameters(), lr=settings["learning_rate"])
    batch = ghost_house.Batch(settings["games"], ghost_house.Rules())

    folder = root / "results" / "step-3.1"
    folder.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    info = {"seed": seed, "commit": commit.stdout.strip(), "settings": settings}

    start = time.perf_counter()
    with open(folder / f"seed-{seed}.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(["update", "hunter_wins", "turns", "policy_loss", "value_loss", "entropy"])
        for update in range(settings["updates"]):
            left = 1 - update / settings["updates"]   # falls from 1 to 0
            optimizer.param_groups[0]["lr"] = settings["learning_rate"] * (0.1 + 0.9 * left)
            entropy_bonus = settings["entropy"] * (0.25 + 0.75 * left)

            data = play(hunter, batch, seed * 1_000_000 + update, rng)
            wins, turns = score(data)
            losses = learn(hunter, optimizer, data, entropy_bonus)
            table.writerow([update, *(round(float(x), 4) for x in (wins, turns, *losses))])
            if update % 20 == 0:
                print(f"seed {seed}  update {update:3d}  hunter wins {wins:.3f}  entropy {losses[2]:.2f}", flush=True)

    # The real result: 10,000 new games that were never used for training.
    test = ghost_house.Batch(10_000, ghost_house.Rules())
    wins, turns = score(play(hunter, test, 999_000_000 + seed, np.random.default_rng(999_000_000 + seed)))
    info |= {"final_wins": round(wins, 4), "final_turns": round(turns, 2), "seconds": round(time.perf_counter() - start)}
    (folder / f"seed-{seed}.json").write_text(json.dumps(info, indent=2) + "\n")
    print(f"seed {seed}  FINAL: hunter wins {wins:.3f}, {turns:.2f} turns, {info['seconds']} seconds\n", flush=True)
    return wins


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    results = [train(seed) for seed in parser.parse_args().seeds]
    print("final win rates:", " ".join(f"{wins:.3f}" for wins in results))
    print("PASSED" if min(results) >= 0.80 else "NOT PASSED", "(every seed must reach 0.800)")
