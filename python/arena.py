"""Lets any ghost play any hunter, and writes down what both of them saw and did."""
import sys
from pathlib import Path

import numpy as np
import torch

import ppo

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "build"))
import ghost_house


class Chaser:
    """The Chaser bot. fakes is the share of turns where it fakes a creak instead."""

    def __init__(self, fakes, rng):
        self.fakes, self.rng = fakes, rng

    def new_games(self):
        pass

    def act(self, view, legal):
        view, legal, games = view.numpy(), legal.numpy(), len(view)
        ghost, hunter = view[:, 24:28].argmax(1), view[:, 0:4].argmax(1)
        way = ghost ^ hunter                                   # 0 same room, 1 or 2 neighbour, 3 diagonal
        action = np.where(way == 3, self.rng.integers(1, 3, games), way)
        fake = 3 + (ghost ^ self.rng.integers(1, 4, games))    # any room but its own
        action = np.where(self.rng.random(games) < self.fakes, fake, action)
        action = np.where(legal[:, 1], action, 0)              # while gone, only silence
        return torch.from_numpy(action), torch.zeros(games)


class Learner:
    """A trained or training agent. It gets only its own view."""

    def __init__(self, agent):
        self.agent = agent

    def new_games(self):
        self.memory = None                                     # empty at the start of every game

    def act(self, view, legal):
        scores, self.memory = self.agent.policy(view[None], self.memory)
        now = ppo.choices(scores[0], legal)
        action = now.sample()
        return action, now.log_prob(action)


@torch.no_grad()
def play(ghost, hunter, batch, seed):
    """Plays one batch of games. Returns the ghost's and the hunter's side of it, turn x game."""
    games = batch.size()
    batch.reset(seed)
    ghost.new_games()
    hunter.new_games()
    done = np.zeros(games, bool)
    ghost_steps, hunter_steps = [], []

    def half_turn(player, see, allowed, view_size, actions):
        view, legal = np.zeros((games, view_size), np.float32), np.zeros((games, actions), bool)
        see(view)
        allowed(legal)
        view, legal = torch.from_numpy(view), torch.from_numpy(legal)
        action, chance = player.act(view, legal)
        return {"view": view, "legal": legal, "action": action, "chance": chance}

    while not done.all():
        running = torch.from_numpy(~done)
        reward = np.zeros(games, np.float32)

        ghost_step = half_turn(ghost, batch.ghost_view, batch.ghost_legal, 28, 7)
        batch.ghost_act(ghost_step["action"].numpy().astype(np.int32))
        hunter_step = half_turn(hunter, batch.hunter_view, batch.hunter_legal, 24, 5)
        # What the hunter's value network may see during training: also the ghost's room now.
        after = np.zeros((games, 28), np.float32)
        batch.ghost_view(after)
        room = torch.from_numpy(after[:, 24:]) * ghost_step["legal"][:, 1:2]   # empty while it's gone
        hunter_step["everything"] = torch.cat([hunter_step["view"], room], 1)
        batch.hunter_act(hunter_step["action"].numpy().astype(np.int32), reward, done)

        reward = torch.from_numpy(reward)
        ghost_steps.append(ghost_step | {"reward": -reward, "running": running})
        hunter_steps.append(hunter_step | {"reward": reward, "running": running})
    return tuple({name: torch.stack([step[name] for step in steps]) for name in steps[0]}
                 for steps in (ghost_steps, hunter_steps))


def hunter_wins(hunter_data):
    return (hunter_data["reward"].sum(0) == 1).float().mean().item()


def average_turns(data):
    return data["running"].sum(0).float().mean().item()


def fake_share(ghost_data):
    """Share of the ghost's turns in the house on which it fakes a creak."""
    in_house = ghost_data["running"] & ghost_data["legal"][:, :, 1]
    return (ghost_data["action"][in_house] >= 3).float().mean().item()
