# Results: does lying help the ghost?

**Yes.** When the ghost can fake creaks, the hunter wins 34% of games instead of 61%. Nobody rewarded the ghost for faking, only for winning.

![How often the hunter wins in four versions of the game](../results/lying.svg)

## The main experiment

Both players learned from scratch, by playing each other, in four versions of the game. Each version was trained 5 times. The numbers are the hunter's wins in %, averaged over the last fifth of training.

| Version | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 | Average |
|---|---|---|---|---|---|---|
| Ghost can't fake | 60.6 | 60.6 | 60.5 | 60.7 | 60.7 | **60.6** |
| Fakes make no sound | 60.9 | 60.9 | 60.5 | 60.7 | 60.5 | **60.7** |
| Ghost can lie | 33.4 | 32.7 | 34.8 | 32.2 | 35.0 | **33.6** |
| Hunter hears nothing | 29.4 | 29.5 | 28.9 | 29.1 | 29.1 | **29.2** |

- **It's the sound that helps.** A ghost whose fakes make no sound has the same buttons, but gains nothing.
- **Lies destroy most of what hearing is worth.** Hearing gives the hunter 31 points, and lying takes 27 of them away.

Both pass marks were written down before these runs: a gap of at least 5 points that luck would rarely give, and at least half of the value of hearing destroyed.

## How the lies work

- **They fool hunters that never met a liar.** Those win 31% against the lying ghosts, and 64% when the fakes are muted.
- **Hunters that grew up with lies** gain nothing clear from muting them. They have already stopped trusting creaks.

## What a lie does to the hunter's memory

The hunter never says where it thinks the ghost is. But it has a memory: 64 numbers that change with every creak. We trained a second network, the mind reader, to guess the ghost's room from those numbers alone. It's a spiking neural network: its 128 neurons send short pulses, a bit like brain cells.

Then we read the memory twice at every fake: with the creak, and as if the house had stayed silent. All numbers are averages over the 5 runs, in %.

| | Trusting hunter, silence | Trusting hunter, fake | Suspicious hunter, silence | Suspicious hunter, fake |
|---|---|---|---|---|
| Belief in the ghost's real room | 55.0 | **15.7** | 67.0 | **68.6** |
| Belief in the faked room | 11.0 | **65.9** | 8.1 | **6.4** |
| Chance of a scare this turn | 31.9 | **39.1** | 20.8 | **22.0** |

Trusting hunters grew up without fakes. Suspicious hunters grew up with the lying ghost.

![How a lie moves the belief of trusting and suspicious hunters](../results/belief.svg)

- **A lie moves the belief of a trusting hunter** into the wrong room, in all 5 runs. It also gets that hunter scared more often, again in all 5.
- **Suspicious hunters ignore it.** One fake hardly changes what their memory says.

We wrote down four goals before this test. Three passed, and one did not:

| Goal | Result |
|---|---|
| The reader finds the ghost in at least 75% of the turns of honest games, for every run | **Not passed:** 77.5, 72.7, 87.5, 82.2 and 84.9 |
| One fake takes at least 20 points of belief from the real room, in every run | Passed: 28 to 50 |
| Suspicious hunters lose less in every run, and on average less than a quarter as much | Passed: they lose nothing |
| A fake makes trusting hunters at least 1 point more likely to be scared, and more likely in at least 4 of 5 runs | Passed: 7 points, in 5 of 5 |

Two warnings:

- **The reader shows what the memory holds, not what the hunter thinks.** The memory of a hunter that never learned anything is just as easy to read (80.7% against 80.9%). So the training didn't put the ghost's room there. Any memory that hears the creaks has it.
- **The spiking network isn't better than a normal one.** Both find the ghost in 80.9% of the turns.

## What this doesn't show

- **It doesn't show clever lying.** Against trusting hunters, faking in random rooms worked about as well, so this test did not pass. Against the hunter it trained with, random rooms were 7 points worse for the ghost. That may be a sign of choice, but we had set no mark for it.
- **How often the ghost fakes means nothing.** It fakes on 38 to 65% of its turns, but ghosts with silent fakes do the same on 43 to 60%.
- **The players aren't perfect.** New opponents, trained only to beat one player, found big weak spots in the lying game. An earlier goal, beating every simple bot in at least 80% of games, was not met.
- **Between strong players, the gap is probably much smaller.** A hunter trained only to beat our best liar won 58%, while our best hunter in the silent game still won 62% against ghosts trained to beat it. That leaves about 4 points instead of 27.

## Run it yourself

```bash
python python/train_lies.py    # the main experiment, about 20 minutes with a GPU
python python/test_lies.py     # how the lies work, about 6 minutes
python python/plot_lies.py     # draws the graph
python python/read_lies.py     # what a lie does to the hunter's memory
python python/plot_belief.py   # draws the second graph
```
