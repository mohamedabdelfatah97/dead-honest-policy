"""A spiking neuron, written from scratch.

A normal neuron answers with a number. A spiking one lives through time, in small ticks:
it collects charge, loses a bit of it every tick, and when it's full it fires a spike.
More input means more spikes, so the answer is in how often it fires.

Learning needs a trick. A spike is all or nothing, so a tiny change of the charge usually
changes nothing, and PyTorch finds no direction to learn in. When learning looks back, we
pretend that firing was a smooth slope: steep near a full charge, and flat far away from it.
"""
import torch

keeps = 0.8                        # the share of its charge a neuron keeps from tick to tick
full = 1.0                         # the charge at which it fires


class Fire(torch.autograd.Function):
    """Forwards a real spike, backwards the smooth slope (called a surrogate gradient)."""

    @staticmethod
    def forward(memo, charge):
        memo.save_for_backward(charge)
        return (charge > full).to(charge.dtype)

    @staticmethod
    def backward(memo, blame):
        charge, = memo.saved_tensors
        return blame / (1 + 4 * (charge - full).abs()) ** 2


fire = Fire.apply


def run(current, ticks):
    """Feeds the same current into the neurons at every tick. Returns the spikes, tick x neuron."""
    charge = torch.zeros_like(current)
    spikes = []
    for _ in range(ticks):
        charge = keeps * charge + current
        spike = fire(charge)
        charge = charge - full * spike                     # firing costs charge
        spikes.append(spike)
    return torch.stack(spikes)


if __name__ == "__main__":
    for current in (0.1, 0.25, 0.5, 0.75, 1.0):
        spikes = run(torch.tensor([current]), 30)[:, 0]
        print(f"current {current:4.2f}  {''.join('|' if spike else '.' for spike in spikes)}  {int(spikes.sum())} spikes")
