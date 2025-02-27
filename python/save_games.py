"""Plays single games and writes down everything that happens, turn by turn.

The files hold the whole truth, so film_games.py (and later Godot) never needs the rules.
A creak has a room and a "fake" mark. The hunter never gets that mark while playing.
"""
import json

import numpy as np
import torch

import arena
import ppo
from arena import Learner, ghost_house
from test_lies import load
from train_lies import rules_for

folder = arena.root / "results" / "games"
ghost_moves = ("silent", "move sideways", "move up or down", "fake", "fake", "fake", "fake")
hunter_moves = ("wait", "move sideways", "move up or down", "light", "photo")


def beginners(seed):
    """Two players that have never learned anything."""
    torch.manual_seed(seed)
    return ppo.Agent(28, 7, memory=True), ppo.Agent(24, 5, memory=True)


def look(batch):
    """The whole table right now. The ghost's view has everything the hunter sees, plus the ghost's room."""
    view = np.zeros((1, 28), np.float32)
    batch.ghost_view(view)
    view = view[0]
    gone = round(3 * float(view[10]))
    return {"hunter_room": int(view[:4].argmax()),
            "ghost_room": None if gone else int(view[24:].argmax()),
            "candles": [bool(lit) for lit in view[4:8]],
            "courage": round(3 * float(view[8])), "film": round(3 * float(view[9])), "ghost_gone": gone,
            "frightened": bool(view[12]), "photo_hit": bool(view[13])}


@torch.no_grad()
def play_one(ghost, hunter, number, reader=None):
    """Plays one game. The number decides all the luck in it. A mind reader can watch the hunter's memory."""
    torch.manual_seed(number)
    batch = ghost_house.Batch(1, rules_for("real"))
    batch.reset(number)
    ghost, hunter = Learner(ghost), Learner(hunter)
    ghost.new_games()
    hunter.new_games()
    start, turns = look(batch), []
    done, reward = np.zeros(1, bool), np.zeros(1, np.float32)
    while not done[0]:
        view, legal = np.zeros((1, 28), np.float32), np.zeros((1, 7), bool)
        batch.ghost_view(view)
        batch.ghost_legal(legal)
        ghost_action, _ = ghost.act(torch.from_numpy(view), torch.from_numpy(legal))
        batch.ghost_act(ghost_action.numpy().astype(np.int32))

        heard, legal, memory = np.zeros((1, 24), np.float32), np.zeros((1, 5), bool), hunter.memory
        batch.hunter_view(heard)
        batch.hunter_legal(legal)
        halfway = look(batch)
        action, _ = hunter.act(torch.from_numpy(heard), torch.from_numpy(legal))
        creak = int(heard[0, 19:].argmax()) - 1
        fake = int(ghost_action) >= 3

        # What was the hunter likely to do, with this creak and if the room had stayed silent?
        chances, thoughts = {}, {}
        silent = heard.copy()
        silent[0, 19:] = (1, 0, 0, 0, 0)
        for name, ears in (("with the creak", heard), ("in silence", silent)):
            scores, mind = hunter.agent.policy(torch.from_numpy(ears)[None], memory)
            now = ppo.choices(scores[0], torch.from_numpy(legal)).probs[0]
            chances[name] = [round(float(chance), 3) for chance in now]
            if reader:
                thoughts[name] = reader.explain(mind[0])

        batch.hunter_act(action.numpy().astype(np.int32), reward, done)
        turns.append({"ghost_does": ghost_moves[int(ghost_action)], "ghost_room": halfway["ghost_room"],
                      "creak": None if creak < 0 else {"room": creak, "fake": fake},
                      "hunter_does": hunter_moves[int(action)], "hunter_chances": chances,
                      "after": look(batch)} | ({"thoughts": thoughts} if reader else {}))
    return {"game": number, "winner": "hunter" if reward[0] > 0 else "ghost", "start": start, "turns": turns}


def pushed(turn):
    """How many points likelier a fake made the hunter walk into the ghost. 0 if that didn't happen."""
    fooled = turn["creak"] and turn["creak"]["fake"] and turn["after"]["frightened"]
    if not fooled or not turn["hunter_does"].startswith("move"):
        return 0
    action = hunter_moves.index(turn["hunter_does"])
    chances = turn["hunter_chances"]
    return chances["with the creak"][action] - chances["in silence"][action]


if __name__ == "__main__":
    # The clearest lie in the first 1,000 games of all five pairs. It's an example, not a typical turn.
    games, fakes, fooled = [], 0, 0
    for seed in range(1, 6):
        ghost, hunter = load("ghost", "real", seed), load("hunter", "real", seed)
        for number in range(1, 1001):
            game = play_one(ghost, hunter, number) | {"players": f"trained, seed {seed}"}
            pushes = [pushed(turn) for turn in game["turns"]]
            games.append((max(pushes), pushes.index(max(pushes)) + 1, game))
            fakes += sum(bool(turn["creak"] and turn["creak"]["fake"]) for turn in game["turns"])
            fooled += sum(push >= 0.3 for push in pushes)
    push, lie_turn, lie = max(games, key=lambda one: one[0])
    print(f"{fakes} fakes in {len(games)} games. {fooled} of them pushed the hunter into the ghost by 30 points or more.")
    print(f"clearest lie: {lie['players']}, game {lie['game']}, turn {lie_turn}, {100 * push:.0f} points")

    # Before and after: simply game number 1, with the pair that also told the clearest lie.
    seed = int(lie["players"].split()[-1])
    before = play_one(*beginners(seed), 1) | {"players": f"untrained, seed {seed}"}
    after = play_one(load("ghost", "real", seed), load("hunter", "real", seed), 1) | {"players": lie["players"]}
    folder.mkdir(parents=True, exist_ok=True)
    for name, game in (("before", before), ("after", after), ("lie", lie | {"lie_turn": lie_turn})):
        (folder / f"{name}.json").write_text(json.dumps(game, indent=1) + "\n")
        print(f"{name}: {len(game['turns'])} turns, the {game['winner']} wins")
