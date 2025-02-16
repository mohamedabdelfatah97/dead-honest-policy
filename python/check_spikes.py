"""Tests the spiking neuron against rules we can work out by hand."""
import torch
from torch import nn

from spikes import fire, run


def by_hand(current, ticks):
    """The same neuron again, one step at a time and without PyTorch."""
    charge, spikes = 0.0, []
    for _ in range(ticks):
        charge = 0.8 * charge + current
        spikes.append(1.0 if charge > 1 else 0.0)
        if spikes[-1]:
            charge -= 1
    return spikes


# With current 0.5 the charge goes 0.5, 0.9, 1.22: it fires on tick 3 and keeps 0.22.
assert run(torch.tensor([0.5]), 3)[:, 0].tolist() == [0, 0, 1]

currents = torch.linspace(-1, 2, 61, dtype=torch.float64)
spikes = run(currents, 40)
for number, current in enumerate(currents.tolist()):
    assert spikes[:, number].tolist() == by_hand(current, 40), f"wrong spikes for current {current:.2f}"

# A leaking neuron settles at 5 times its current, so up to 0.2 it never gets full.
count = spikes.sum(0)
assert (count[currents < 0.199] == 0).all(), "it fired without enough current"
assert (count[currents > 0.21] > 0).all(), "it never fired, but should have"
assert (count.diff() >= 0).all(), "more current gave fewer spikes"

# Neurons don't disturb each other.
assert torch.equal(run(currents[7:8], 40)[:, 0], spikes[:, 7])
print("the spiking neuron works")

# The slope is steepest at a full charge, and the same on both sides of it.
charge = torch.tensor([0.0, 0.5, 1.0, 1.5, 2.0], requires_grad=True)
fire(charge).sum().backward()
slope = charge.grad
assert slope.argmax() == 2 and slope[1] == slope[3] and slope[0] == slope[4] and (slope > 0).all()

# Can spiking neurons learn? The question "is exactly one of the two on?" needs a hidden layer.
# Only the weights in front of the spikes may learn, so it can't work without the trick.
torch.manual_seed(1)
questions = torch.tensor([[0.0, 0], [0, 1], [1, 0], [1, 1]])
answers = torch.tensor([0, 1, 1, 0])
first, last = nn.Linear(2, 64), nn.Linear(64, 2)
optimizer = torch.optim.Adam(first.parameters(), 0.02)
for _ in range(500):
    scores = last(run(first(questions), 20).mean(0))
    loss = nn.functional.cross_entropy(scores, answers)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
assert torch.equal(scores.argmax(1), answers), "it didn't learn"
print(f"spiking neurons can learn (error {loss.item():.3f}, guessing would be 0.693)")
