"""Checks saved games against docs/rules.md, turn by turn.

The rules are written here a second time on purpose, and only for this check. If the C++ game
(or later Godot) breaks a rule, the two disagree. Without file names it checks results/games.
"""
import json
import sys
from pathlib import Path

steps = {"move sideways": 1, "move up or down": 2}


def check(game):
    """Stops with an error at the first turn that breaks a rule."""
    now = game["start"]
    assert now["hunter_room"] == 0 and now["ghost_room"] in (1, 2, 3), "wrong start"
    assert now["courage"] == now["film"] == 3 and not any(now["candles"]), "wrong start"
    for number, turn in enumerate(game["turns"], 1):
        ghost, hunter, creak, after = turn["ghost_does"], turn["hunter_does"], turn["creak"], turn["after"]

        # The ghost's half of the turn.
        room = now["ghost_room"]
        if room is None:
            assert ghost == "silent" and creak is None, f"turn {number}: the ghost is away, but does something"
        else:
            room ^= steps.get(ghost, 0)
            if ghost == "fake":
                assert creak["fake"] and creak["room"] != room, f"turn {number}: wrong fake"
            elif creak:
                assert ghost in steps and creak == {"room": room, "fake": False}, f"turn {number}: wrong creak"
        assert turn["ghost_room"] == room, f"turn {number}: the ghost is in the wrong room"

        # The hunter's half.
        place = now["hunter_room"] ^ steps.get(hunter, 0)
        candles, film = list(now["candles"]), now["film"]
        if hunter == "light":
            assert not candles[place], f"turn {number}: this candle was already lit"
            candles[place] = True
        if hunter == "photo":
            film -= 1
            assert film >= 0, f"turn {number}: no film left"
        won = all(candles)
        hit = room == place and hunter == "photo"
        scared = room == place and hunter != "photo" and not won
        courage = now["courage"] - scared
        expected = {"hunter_room": place, "candles": candles, "film": film, "courage": courage,
                    "photo_hit": hit, "frightened": scared}
        for name, value in expected.items():
            assert after[name] == value, f"turn {number}: {name} should be {value}, not {after[name]}"

        # The end of the turn: the ghost's absence, and who won.
        if not won and courage > 0:
            assert after["ghost_gone"] == (3 if hit else max(0, now["ghost_gone"] - 1)), f"turn {number}: wrong absence"
            if now["ghost_gone"] == 1:
                assert after["ghost_room"] not in (None, place), f"turn {number}: wrong return"
            elif not hit:
                assert after["ghost_room"] == room, f"turn {number}: the ghost jumped"
        over = won or courage == 0 or number == 20
        assert over == (number == len(game["turns"])), f"turn {number}: the game ends at the wrong time"
        now = after
    assert game["winner"] == ("hunter" if won else "ghost"), "wrong winner"


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent.parent / "results" / "games"
    files = [Path(name) for name in sys.argv[1:]] or sorted(folder.glob("*.json"))
    if not files:
        sys.exit("no games found")
    for file in files:
        game = json.loads(file.read_text())
        try:
            check(game)
        except AssertionError as problem:
            sys.exit(f"{file.name}: {problem}")
        print(f"{file.name}: all {len(game['turns'])} turns follow the rules")
