"""Tests the spiking neuron against rules we can work out by hand."""
import torch

from spikes import run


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
