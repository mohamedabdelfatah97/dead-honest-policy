"""Mind readers: they guess where the ghost is from the hunter's memory.

Every reader sees one turn at a time and forgets it again. With a memory of its own, it could
work out the ghost's room by itself, and we would see what the reader knows, not the hunter.
"""
import torch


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
    from test_lies import load, seeds

    print("How often the last creak gives away the ghost's room, in %:")
    for version in ("no-fakes", "real"):
        scores = []
        for seed in seeds:
            tables = collect(load("ghost", version, seed), load("hunter", version, seed), 10_000, seed, version)
            scores.append(right(last_creak(tables), tables))
        print(f"{version:>8}  {sum(scores) / len(scores):.1f}  ", *(f"{score:.1f}" for score in scores))
