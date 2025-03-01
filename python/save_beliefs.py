"""Saves one game in which we can watch the belief: a hunter that never met a liar meets one.

The reader learns in honest games, as in step 4.3. Then we look for the clearest lie. It must take
belief away from the ghost's room, and it must also push the hunter into the ghost. We score a lie
by the weaker of the two, so it can't win with only one of them.
It's the best example out of many games, not a typical turn.
"""
import json

import torch

from minds import collect
from readers import SpikingReader, train
from save_games import folder, play_one, pushed
from test_lies import load, seeds


def moved(turn):
    """How much belief a lie took away from the ghost's real room."""
    quiet, fooled = (turn["thoughts"][when]["belief"][turn["ghost_room"]] for when in ("in silence", "with the creak"))
    return quiet - fooled


if __name__ == "__main__":
    torch.set_num_threads(1)
    best, fakes, clear = (0, None), 0, 0
    for seed in seeds:
        torch.manual_seed(seed)
        hunter = load("hunter", "no-fakes", seed)
        lesson = collect(load("ghost", "no-fakes", seed), hunter, 20_000, 10 * seed + 1, "no-fakes")
        reader = train(SpikingReader(), lesson).cpu()
        liar = load("ghost", "real", seed)
        for number in range(1, 201):
            game = play_one(liar, hunter, number, reader) | {"players": f"trusting hunter and liar, seed {seed}"}
            for place, turn in enumerate(game["turns"], 1):
                if turn["creak"] and turn["creak"]["fake"]:
                    score = min(moved(turn), pushed(turn))
                    fakes, clear = fakes + 1, clear + (score >= 0.3)
                    if score > best[0]:
                        best = score, game | {"lie_turn": place}
    game = best[1]
    turn = game["turns"][game["lie_turn"] - 1]
    print(f"{fakes} fakes in {200 * len(seeds)} games. {clear} of them moved the belief and the hunter by 30 points or more.")
    print(f"clearest lie: {game['players']}, game {game['game']}, turn {game['lie_turn']}: "
          f"belief down {100 * moved(turn):.0f} points, the hunter's walk into the ghost up {100 * pushed(turn):.0f}")
    (folder / "belief.json").write_text(json.dumps(game) + "\n")
