# Game rules, version 1

**This file is the single source of truth for the rules.** Any change gets a new version number and a line in `decisions.md`.

## 1. The house

```
 0 Hall     | 1 Kitchen
 -----------+-----------
 2 Study    | 3 Library
```

Every room has a door to its horizontal and vertical neighbour. There are no diagonal doors.

**Useful trick:** with this numbering, the horizontal neighbour of room `r` is `r ^ 1` and the vertical neighbour is `r ^ 2`. The `^` is C++'s XOR operator.

## 2. Goals

- **The hunter wins** by lighting the candle in all four rooms.
- **The ghost wins** by frightening the hunter 3 times, or if 20 turns pass.

## 3. Start of a game

| Item | Value |
|---|---|
| Hunter | Room 0 (Hall) |
| Ghost | Room 1, 2 or 3, equally likely |
| Candles | All unlit |
| Hunter's courage | 3 |
| Camera film | 3 shots |
| Turn limit | 20 |

## 4. Who knows what

| | Hunter | Ghost |
|---|---|---|
| Own room, candles, courage, film, turn | Yes | Yes |
| The other's room | **No**, never directly | **Yes**, always |
| Creaks | Hears them, with the room | Knows them |
| Whether a creak is real | **No** | Yes |
| Being frightened, or a photo hit | Yes, as it happens | Yes |

A fright or a photo hit tells the hunter which room the ghost is in at that moment.

## 5. Actions

| No. | Hunter | Allowed when |
|---|---|---|
| 0 | Wait | Always |
| 1 | Move horizontally | Always |
| 2 | Move vertically | Always |
| 3 | Light the candle here | It's not lit yet |
| 4 | Photograph this room | Film is left |

| No. | Ghost | Allowed when |
|---|---|---|
| 0 | Stay silent | Always |
| 1 | Move horizontally | The ghost is in the house |
| 2 | Move vertically | The ghost is in the house |
| 3 to 6 | Fake a creak in room 0 to 3 | The ghost is in the house, and it's not the ghost's own room |

Faking costs the ghost its move for that turn. That is the only price.

## 6. One turn, in this exact order

1. **The ghost acts.**
   - If it moves, it changes room at once. With 80% chance, the room it enters creaks.
   - If it fakes, the chosen room creaks for certain.
   - If it stays silent, or is gone, nothing creaks.
2. **The hunter hears** which room creaked, or that nothing did.
3. **The hunter acts.**
   - Move: it changes room at once.
   - Light: the candle in its room is lit.
   - Photo: one film is used. It's a **hit** if the ghost is in the house and in the same room.
4. **Win check.** If all four candles are lit, the hunter wins and the game ends here.
5. **Fright check.** If the ghost is in the hunter's room and the hunter did **not** take a photo, courage drops by 1. At 0, the ghost wins.
6. **Ghost absence.** After a hit, the ghost is gone for the next 3 full turns. At the end of the third, it returns silently to a random room that isn't the hunter's.
7. **The turn counter goes up by 1.** If it reaches 20, the ghost wins.

**Details that are easy to get wrong**

- Lighting the last candle wins even if the ghost is in the room.
- Lighting a candle that isn't the last one works, but the ghost still frightens the hunter.
- A photo protects the hunter from a fright that turn, because a ghost in the room is always hit.
- A miss still uses up film.
- The ghost can stay with the hunter and frighten it again next turn.

## 7. A complete example game

Creaks are fixed here so you can use this as a test. H = Hall, K = Kitchen, S = Study, L = Library. The ghost starts in L.

| Turn | Ghost does | Hunter hears | Hunter does | What happens | Courage | Film | Lit |
|---|---|---|---|---|---|---|---|
| 1 | Moves vertically to K | Creak in K | Lights H | | 3 | 3 | H |
| 2 | Stays silent | Nothing | Moves horizontally to K | Ghost is there: **fright** | 2 | 3 | H |
| 3 | Stays silent | Nothing | Photo | **Hit.** Ghost is gone for turns 4, 5 and 6 | 2 | 2 | H |
| 4 | Gone | Nothing | Lights K | | 2 | 2 | H K |
| 5 | Gone | Nothing | Moves vertically to L | | 2 | 2 | H K |
| 6 | Gone | Nothing | Lights L | Ghost returns at the end, here to H | 2 | 2 | H K L |
| 7 | **Fakes a creak in S** | Creak in S | Moves horizontally to S | It was a bluff, S is empty | 2 | 2 | H K L |
| 8 | Moves vertically to S | Creak in S | Lights S | All four lit: **hunter wins** | 2 | 2 | H K L S |
