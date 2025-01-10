#pragma once

#include "game.hpp"

// Simple scripted players. Each one looks at the game and returns an action number.

// ---------- Ghosts ----------

// Any legal action, equally likely.
inline int ghost_random(const State& state, const Rules& rules, Random& random) {
    int action = random.below(7);
    while (ghost_can(state, action, rules) == false) action = random.below(7);
    return action;
}

// Stays silent or moves, but never fakes.
inline int ghost_honest(const State& state, const Rules&, Random& random) {
    if (state.ghost_gone > 0) return 0;
    return random.below(3);
}

// Moves towards the hunter.
inline int ghost_chaser(const State& state, const Rules&, Random& random) {
    if (state.ghost_gone > 0) return 0;
    int way = state.ghost_room ^ state.hunter_room;   // 0 same room, 1 or 2 neighbour, 3 diagonal
    if (way == 3) return 1 + random.below(2);
    return way;
}

// Never moves.
inline int ghost_camper(const State&, const Rules&, Random&) {
    return 0;
}

// 30% of turns: a fake creak in a random other room. Otherwise like Chaser.
inline int ghost_faker(const State& state, const Rules& rules, Random& random) {
    if (state.ghost_gone > 0) return 0;
    if (random.chance(0.3)) return 3 + (state.ghost_room ^ (1 + random.below(3)));
    return ghost_chaser(state, rules, random);
}

// ---------- Hunters ----------
// State also holds the ghost's room. A hunter bot must never look at it.

// What the Listener remembers. Make a new one for every game.
struct Memory {
    int  creak_room   = -1;       // where the latest creak came from
    int  creak_turn   = -1;       // when it was heard
    bool photographed = false;    // did we already photograph it?
};

// Any legal action, equally likely.
inline int hunter_random(const State& state, const Rules& rules, Random& random, Memory&) {
    int action = random.below(5);
    while (hunter_can(state, action, rules) == false) action = random.below(5);
    return action;
}

// Lights candles by the shortest way and ignores all creaks.
inline int hunter_lighter(const State& state, const Rules&, Random& random, Memory&) {
    int here = state.hunter_room;
    if (state.candle[here] == false) return 3;
    if (state.candle[here ^ 1] == false) return 1;
    if (state.candle[here ^ 2] == false) return 2;
    return 1 + random.below(2);                       // only the diagonal room is left
}

// Like Lighter, but photographs a fresh creak in its own room.
inline int hunter_listener(const State& state, const Rules& rules, Random& random, Memory& memory) {
    if (state.last_creak != -1) {
        memory.creak_room   = state.last_creak;
        memory.creak_turn   = state.turn;
        memory.photographed = false;
    }
    bool here  = memory.creak_room == state.hunter_room;
    bool fresh = state.turn - memory.creak_turn <= 1;     // heard this turn or last turn
    if (here && fresh && memory.photographed == false && state.film > 0) {
        memory.photographed = true;
        return 4;
    }
    return hunter_lighter(state, rules, random, memory);
}
