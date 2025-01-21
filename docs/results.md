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
```
