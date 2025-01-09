#include "game.hpp"

#include <cassert>

// Rules needs no name here, because no hunter action depends on it yet.
bool hunter_can(const State& state, int action, const Rules&) {
    switch (action) {
        case 0: return true;                               // wait
        case 1: return true;                               // move horizontally
        case 2: return true;                               // move vertically
        case 3: return !state.candle[state.hunter_room];   // light the candle here
        case 4: return state.film > 0;                     // photograph this room
        default: return false;                             // no such action
    }
}

bool ghost_can(const State& state, int action, const Rules& rules) {
    if (action == 0) return true;               // stay silent, always allowed
    if (state.ghost_gone > 0) return false;     // gone: nothing else is allowed
    if (action == 1 || action == 2) return true;   // move
    if (action >= 3 && action <= 6) {           // fake a creak in room 0 to 3
        int room = action - 3;
        return rules.ghost_can_fake && room != state.ghost_room;
    }
    return false;                               // no such action
}

void ghost_acts(State& state, int action, const Rules& rules, Random& random) {
    assert(ghost_can(state, action, rules));    // an illegal action stops the program

    state.last_creak = -1;                      // silence, unless something creaks below

    if (action == 1 || action == 2) {           // move: 1 horizontally, 2 vertically
        state.ghost_room = state.ghost_room ^ action;
        if (random.chance(rules.creak_chance)) state.last_creak = state.ghost_room;
    } else if (action >= 3) {                   // fake: always creaks, the ghost stays put
        state.last_creak = action - 3;
    }
}
