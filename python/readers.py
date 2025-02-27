"""Mind readers: they guess where the ghost is from the hunter's memory.

Every reader sees one turn at a time and forgets it again. With a memory of its own, it could
work out the ghost's room by itself, and we would see what the reader knows, not the hunter.
"""
import torch
from torch import nn

from spikes import run

steps, group = 1500, 8192          # how often a reader learns, and from how many turns at once
device = "cuda" if torch.cuda.is_available() else "cpu"


class NormalReader(nn.Module):
    """One hidden layer, then a score for each of the four rooms."""

    def __init__(self, inputs=64, hidden=128):
        super().__init__()
        self.first = nn.Linear(inputs, hidden)
        self.last = nn.Linear(hidden, 4)

    def forward(self, mind):
        return self.last(torch.relu(self.first(mind)))


class SpikingReader(nn.Module):
    """The same size, but the hidden neurons spike. How often each one fires decides the scores."""

    def __init__(self, inputs=64, hidden=128, ticks=16):
        super().__init__()
        self.first = nn.Linear(inputs, hidden)
        self.last = nn.Linear(hidden, 4)
        self.ticks = ticks

    def spikes(self, mind):
        return run(self.first(mind), self.ticks)

    def forward(self, mind):
        return self.last(self.spikes(mind).mean(0))

    @torch.no_grad()
    def explain(self, mind):
        """For the films: the belief in each room, and which neurons fired at every tick."""
        spikes = self.spikes(mind)[:, 0]
        return {"belief": [round(float(share), 3) for share in self(mind)[0].softmax(0)],
                "spikes": [tick.nonzero()[:, 0].tolist() for tick in spikes]}


def train(reader, tables, sees="mind"):
    """Shows the reader memories together with the true room, until it can guess the room."""
    reader.to(device)
    mind = tables[sees][tables["counts"]].to(device)
    room = tables["room"][tables["counts"]].to(device)
    optimizer = torch.optim.Adam(reader.parameters(), 0.003)
    slower = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
    for _ in range(steps):
        some = torch.randint(len(mind), (group,), device=device)
        loss = nn.functional.cross_entropy(reader(mind[some]), room[some])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        slower.step()
    return reader


@torch.no_grad()
def belief(reader, mind):
    """How likely the reader finds each room, turn x game x room. Adds up to 1."""
    return reader(mind.to(device)).softmax(-1).cpu()


def last_creak(tables):
    """The simplest guess: the ghost is where the last creak was. Before the first creak, room 1."""
    guess = tables["creak"].clone()
    guess[0] = torch.where(guess[0] < 0, 1, guess[0])
    for turn in range(1, len(guess)):
        guess[turn] = torch.where(guess[turn] < 0, guess[turn - 1], guess[turn])
    return guess


def right(guess, tables, only=None):
    """How often the guess is the ghost's room, in %. only picks some of the turns."""
    turns = tables["counts"] if only is None else tables["counts"] & only
    return 100 * (guess == tables["room"])[turns].float().mean().item()


if __name__ == "__main__":
    from minds import collect
    from test_lies import load
    from train_lies import calm_gpu

    if device == "cuda":
        calm_gpu()
    torch.manual_seed(1)
    ghost, hunter = load("ghost", "real", 1), load("hunter", "real", 1)
    learn, test = collect(ghost, hunter, 20_000, 1), collect(ghost, hunter, 10_000, 2)     # never the same games
    print("How often each guess finds the ghost in new games, in %, for the first pair:")
    print(f"    last creak  {right(last_creak(test), test):.1f}")
    for name, reader in (("normal", NormalReader()), ("spiking", SpikingReader())):
        train(reader, learn)
        print(f"{name:>7} reader  {right(belief(reader, test['mind']).argmax(2), test):.1f}")
    with torch.no_grad():
        busy = reader.spikes(test["mind"][test["counts"]].to(device)).mean().item()
    print(f"a spiking neuron fires on {100 * busy:.0f}% of the ticks")
