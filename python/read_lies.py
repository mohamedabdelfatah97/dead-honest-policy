"""Step 4.3: do lies change what the hunter believes? Uses the players from step 4.1.
None of them learns anything here, only the mind readers do.

Trusting hunters grew up without fakes. Their readers learn in honest games, so they show what
a creak means to a hunter that never met a liar. Then these hunters meet a ghost that lies.
Suspicious hunters grew up with that ghost. For every fake, we read the memory twice, at the
same moment: with the creak, and as if it had been silent.

Pass marks, fixed before the first run with these players:
1. The reader works: for every pair, it finds the ghost in at least 75% of the turns of honest
   games. On average, the spiking reader is at most 2 points behind the normal one.
2. Lies fool trusting hunters: for every pair, one fake takes at least 20 points of belief away
   from the room where the ghost really is.
3. Suspicious hunters are harder to fool: they lose less in every pair, and on average less
   than a quarter as much.
4. It changes what they do: a fake makes trusting hunters at least 1 point more likely to be
   scared that same turn, and more likely in at least 4 of 5 pairs.
Control: a newborn hunter that never learned anything, but sees and hears the same games. If its
memory is just as easy to read, the reader shows what a memory holds, not what training put there.
"""
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

import arena
import ppo
from minds import collect
from readers import NormalReader, SpikingReader, belief, device, last_creak, right, train
from test_lies import load, seeds
from train_lies import calm_gpu

folder = arena.root / "results" / "step-4.3"


def newborn(tables, seed):
    """What a hunter that never learned would remember of the same games."""
    torch.manual_seed(seed)
    policy = ppo.Agent(24, 5, memory=True).policy
    with torch.no_grad():
        return tables | {"mind": policy.second(torch.tanh(policy.first(tables["view"])))[0]}


def in_room(beliefs, room):
    """How much of the belief is in this room, in %."""
    return 100 * beliefs.gather(2, room.clamp(0)[:, :, None])[:, :, 0]


def scare(hunter, mind, games):
    """The chance, in %, that the hunter gets scared this turn: it's with the ghost, and takes no photo."""
    with torch.no_grad():
        wait, *walk, light, _ = ppo.choices(hunter.policy.last(mind), games["legal"]).probs.unbind(2)
    way = games["view"][:, :, :4].argmax(2) ^ games["room"]        # 0 same room, 1 or 2 next door, 3 too far
    last_candle = games["view"][:, :, 4:8].sum(2) == 3             # lighting it wins before the scare
    stays = wait + light * ~last_candle
    return 100 * (stays * (way == 0) + walk[0] * (way == 1) + walk[1] * (way == 2))


def look(seed):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    if device == "cuda":
        calm_gpu()
    result = {}
    liar = load("ghost", "real", seed)
    for kind, version in (("trusting", "no-fakes"), ("suspicious", "real")):
        ghost, hunter = load("ghost", version, seed), load("hunter", version, seed)
        learn = collect(ghost, hunter, 20_000, 10 * seed + 1, version)
        test = collect(ghost, hunter, 10_000, 10 * seed + 2, version)
        spiking, normal = train(SpikingReader(), learn), train(NormalReader(), learn)
        result[f"{kind}: last creak is right"] = right(last_creak(test), test)
        result[f"{kind}: normal reader is right"] = right(belief(normal, test["mind"]).argmax(2), test)
        result[f"{kind}: spiking reader is right"] = right(belief(spiking, test["mind"]).argmax(2), test)
        control = train(SpikingReader(), newborn(learn, seed))
        result[f"{kind}: newborn control is right"] = right(belief(control, newborn(test, seed)["mind"]).argmax(2), test)

        games = collect(liar, hunter, 10_000, 10 * seed + 3)
        lies = games["counts"] & games["fake"]
        for when, mind in (("silence", games["quiet"]), ("fake", games["mind"])):
            beliefs = belief(spiking, mind)
            result[f"{kind}, {when}: true room"] = in_room(beliefs, games["room"])[lies].mean().item()
            result[f"{kind}, {when}: faked room"] = in_room(beliefs, games["creak"])[lies].mean().item()
            result[f"{kind}, {when}: scared"] = scare(hunter, mind, games)[lies].mean().item()
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(3, multiprocessing.get_context("spawn")) as pool:
        rows = list(pool.map(look, seeds))
    table = {name: np.array([row[name] for row in rows]) for name in rows[0]}
    print("All numbers in %, average and per pair:")
    for name, numbers in table.items():
        print(f"{name:>38} {numbers.mean():6.1f}  ", *(f"{number:5.1f}" for number in numbers))

    spiking, normal = table["trusting: spiking reader is right"], table["trusting: normal reader is right"]
    marks = {"1. the reader works": (spiking >= 75).all() and (normal - spiking).mean() <= 2}
    lost = table["trusting, silence: true room"] - table["trusting, fake: true room"]
    marks["2. lies fool trusting hunters"] = (lost >= 20).all()
    less = table["suspicious, silence: true room"] - table["suspicious, fake: true room"]
    marks["3. suspicious hunters are harder to fool"] = (less < lost).all() and less.mean() < lost.mean() / 4
    risk = table["trusting, fake: scared"] - table["trusting, silence: scared"]
    marks["4. it changes what they do"] = risk.mean() >= 1 and (risk > 0).sum() >= 4
    for name, passed in marks.items():
        print(name, "PASSED" if passed else "NOT PASSED")

    folder.mkdir(parents=True, exist_ok=True)
    saved = {"percent_per_pair": {name: [round(float(number), 2) for number in numbers] for name, numbers in table.items()},
             "passed": {name: bool(passed) for name, passed in marks.items()}}
    (folder / "lies.json").write_text(json.dumps(saved, indent=2) + "\n")
