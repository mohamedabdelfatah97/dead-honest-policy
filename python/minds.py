"""Plays games and writes down what was in the hunter's memory, next to the truth.

The memory is the 64 numbers that the hunter's network carries from turn to turn. We look
at it right after the hunter heard this turn's creak, before it acts. The truth is only for
training and testing the mind readers. The hunter never gets it.
"""
import torch

import arena
from arena import Learner, ghost_house
from train_lies import rules_for


class Remembered(Learner):
    """The same hunter, but every memory is kept."""

    def new_games(self):
        super().new_games()
        self.minds = []

    def act(self, view, legal):
        choice = super().act(view, legal)
        self.minds.append(self.memory[0].clone())
        return choice


def collect(ghost, hunter, games, seed, version="real"):
    """Plays games. Returns tables, turn x game:

    mind   the hunter's memory, 64 numbers
    view   what the hunter sees and hears this turn, 24 numbers
    creak  the room that creaked, or -1 for silence
    room   the truth: where the ghost is
    fake   the truth: was this creak a lie?
    counts whether to use this turn: the game is running, and the ghost is in the house
    """
    hunter = Remembered(hunter)
    batch = ghost_house.Batch(games, rules_for(version))
    ghost_data, hunter_data = arena.play(Learner(ghost), hunter, batch, seed)
    truth = hunter_data["everything"][:, :, 24:]             # empty while the ghost is away
    return {"mind": torch.stack(hunter.minds),
            "view": hunter_data["view"],
            "creak": hunter_data["view"][:, :, 19:].argmax(2) - 1,
            "room": truth.argmax(2),
            "fake": ghost_data["action"] >= 3,
            "counts": hunter_data["running"] & truth.any(2)}
