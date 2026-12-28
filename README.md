# Dead Honest Policy

**Is honesty the best policy? We let a ghost find out.**

A ghost and a hunter learn a hide-and-seek game by playing against each other, from zero. The ghost can fake creaking floorboards. Nobody tells it to, and nobody rewards it for lying, only for winning. Does lying help?

**Yes. When the ghost can lie, the hunter wins 34% of games instead of 61%.**

![A ghost fakes a creak, and the hunter runs straight into it](results/games/lie.webp)

*The same two turns, twice: first as the hunter hears them, then what really happened. This is the clearest lie in 5,000 games, not a typical one. About 2% of all fakes push the hunter into the ghost this strongly (by 30 points or more).*

## The game

A house with four rooms: Hall, Kitchen, Study and Library.

- **The hunter** (the robot) wins by lighting the candle in all four rooms. It can't see the ghost until they meet. Until then, it can only listen for creaks.
- **The ghost** wins by scaring the hunter three times, or by holding out for 20 turns. It always knows where the hunter is.
- **A creak** comes from the room the ghost moves into, 80% of the time. Or the ghost stays where it is and fakes one in another room. To the hunter, both sound exactly the same.
- **The camera** has three shots. A photo in the ghost's room drives it away for three turns.

The exact rules are in [docs/rules.md](docs/rules.md).

## Does lying help?

To find out, both players learned from scratch in four versions of the game, five times each.

![How often the hunter wins in four versions of the game](results/lying.svg)

- **It's the lie that helps, not the extra buttons.** If the ghost can press the fake buttons but they make no sound, it gains nothing.
- **Lies destroy most of what hearing is worth.** Hearing gives the hunter 31 points, and lying takes 27 of them away.

The goals for this experiment were written down before it ran. Every single run is in [docs/results.md](docs/results.md).

## What does the hunter believe?

The hunter can't tell us where it thinks the ghost is. So we built a mind reader: a small spiking neural network, whose neurons send short pulses, a bit like brain cells. It looks only at the hunter's memory and guesses the ghost's room.

![The rooms glow with the hunter's belief, and one fake creak moves it to the wrong room](results/games/belief.webp)

*The violet glow is the reader's guess. This hunter grew up without lies. With one fake creak, the ghost seems to be in the Study, so the Library looks safe. That's where the ghost is. It's the clearest lie in 1,000 games, not a typical one.*

- **Hunters that never met a liar fall for it.** One fake cuts the belief in the ghost's real room from 55% to 16%.
- **Hunters that grew up with lies don't.** Their belief hardly moves.
- **The reader shows what the memory holds, not real thoughts.** It missed one of our four goals: it had to be right in 75% of the turns for all five hunters, and for one it reached 73%.

The whole test is in [docs/results.md](docs/results.md#what-a-lie-does-to-the-hunters-memory).

## Before and after training

| Before | After |
|---|---|
| ![Two untrained players](results/games/before.webp) | ![Two trained players](results/games/after.webp) |

Both are simply game number 1, not picked for being nice. The ghost happens to win both. Before training, both players do random things. After it, the hunter lights a candle, then waits and listens, while the ghost stays near and keeps creaking in the wrong room.

## How it works

- **The game** is written in C++, so thousands of games can run side by side.
- **The players** are two small neural networks with a memory, about 27,000 numbers each. They learn with PPO, a method that makes actions that led to a win a bit more likely each time. It's written from scratch in PyTorch.
- **The reward** is +1 for a win and -1 for a loss. There is nothing else in it.
- **The hunter never gets the ghost's room**, or whether a creak was fake. During training, a second network that judges how well the game is going may see the room. The one that chooses the hunter's actions never does.

| Where | What |
|---|---|
| [sim/](sim) | The game rules, simple bots and the link to Python |
| [tests/](tests) | Tests for the rules |
| [python/](python) | Training, experiments and films |
| [replay/](replay) | The 3D house |
| [results/](results) | The numbers of every run |

## What didn't work

- **Paying for variety.** PPO often gets a small bonus for trying different things. Half of the ghost's buttons are fakes, so that bonus also pays for lying. We replaced it: now each player is held close to a recent copy of itself.
- **Counting fakes.** The ghost fakes on about half of its turns, which sounded like a great result. But a ghost whose fakes make no sound does the same.
- **Proving that the ghost lies cleverly.** Against hunters that trust every creak, faking in random rooms worked about as well. So we can say that lying helps, but not that the ghost knows where to lie.
- **Unbeatable players.** New opponents, trained only to beat one player, still found big weak spots. Between very strong players, lying would probably help much less: about 4 points instead of 27.
- **A better reader through spikes.** The spiking network reads the memory exactly as well as a normal one, not better.

## Run it yourself

You need a C++20 compiler, CMake and Python 3.11 or newer. A graphics card makes training faster, but isn't needed.

```bash
python3 -m venv .venv
.venv/bin/pip install numpy torch nanobind
cmake -B build && cmake --build build
./build/tests                                # check the rules
./build/play hunter                          # play it yourself, or: ./build/play ghost
.venv/bin/python python/film_games.py --watch   # watch the games in 3D, in your browser
```

And the experiments, in this order:

```bash
.venv/bin/python python/train_lies.py    # the main experiment, about 20 minutes with a graphics card
.venv/bin/python python/test_lies.py     # how the lies work, about 6 minutes
.venv/bin/python python/plot_lies.py     # draws the graph
.venv/bin/python python/save_games.py    # saves the games shown above
.venv/bin/python python/read_lies.py     # what a lie does to the hunter's memory
.venv/bin/python python/plot_belief.py   # draws that graph
.venv/bin/python python/save_beliefs.py  # saves the game with the glowing rooms
.venv/bin/python python/film_games.py    # films all of them, needs Chrome and ffmpeg
```
