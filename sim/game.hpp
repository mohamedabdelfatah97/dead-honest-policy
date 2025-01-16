#pragma once

#include "random.hpp"

// Everything needed to continue a game, and nothing else.
struct State {
    int  hunter_room;     // 0 Hall, 1 Kitchen, 2 Study, 3 Library
    int  ghost_room;      // same numbers, meaningless while the ghost is gone
    bool candle[4];       // is the candle in each room lit?
    int  courage;         // 3 down to 0
    int  film;            // 3 down to 0
    int  ghost_gone;      // turns until it returns, 0 = in the house
    int  turn;            // 0 to 20
    int  last_creak;      // room, or -1 for silence
    int  hunter_last;     // the hunter's last action, 0 at the start
    bool frightened;      // happened in the last turn
    bool photo_hit;       // happened in the last turn
};

// All numbers that define the game live here.
struct Rules {
    int    turn_limit      = 20;
    int    courage         = 3;
    int    film            = 3;
    int    gone_turns      = 3;
    double creak_chance    = 0.8;
    bool   ghost_can_fake  = true;
    bool   hunter_can_hear = true;
    bool   fakes_are_heard = true;   // false: a fake costs the turn but makes no sound
};

// Is this action allowed right now? Only answers, never changes the state.
bool hunter_can(const State& state, int action, const Rules& rules);
bool ghost_can(const State& state, int action, const Rules& rules);

// Steps 1 and 2 of a turn: the ghost acts, and a room may creak.
void ghost_acts(State& state, int action, const Rules& rules, Random& random);

enum class Result { Running, HunterWins, GhostWins };

// Steps 3 to 7 of a turn: the hunter acts, then we check who won.
Result hunter_acts(State& state, int action, const Rules& rules, Random& random);

// A fresh game: the hunter in the Hall, the ghost in room 1, 2 or 3.
State new_game(const Rules& rules, Random& random);
