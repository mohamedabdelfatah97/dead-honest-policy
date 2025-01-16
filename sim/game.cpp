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
    } else if (action >= 3 && rules.fakes_are_heard) {   // fake: always creaks, the ghost stays put
        state.last_creak = action - 3;
    }
}

Result hunter_acts(State& state, int action, const Rules& rules, Random& random) {
    assert(hunter_can(state, action, rules));

    state.hunter_last = action;
    state.frightened  = false;
    state.photo_hit   = false;

    // Step 3: the hunter acts.
    if (action == 1 || action == 2) state.hunter_room = state.hunter_room ^ action;
    if (action == 3) state.candle[state.hunter_room] = true;

    bool ghost_here = state.ghost_gone == 0 && state.ghost_room == state.hunter_room;
    if (action == 4) {
        state.film -= 1;
        state.photo_hit = ghost_here;
    }

    // Step 4: win check. It comes before the fright, so the last candle always wins.
    if (state.candle[0] && state.candle[1] && state.candle[2] && state.candle[3]) {
        return Result::HunterWins;
    }

    // Step 5: fright check. A photo protects the hunter.
    if (ghost_here && action != 4) {
        state.courage -= 1;
        state.frightened = true;
        if (state.courage == 0) return Result::GhostWins;
    }

    // Step 6: ghost absence. The turn of the hit itself isn't counted down.
    if (state.photo_hit) {
        state.ghost_gone = rules.gone_turns;
    } else if (state.ghost_gone > 0) {
        state.ghost_gone -= 1;
        if (state.ghost_gone == 0) {
            state.ghost_room = state.hunter_room ^ (1 + random.below(3));   // any other room
        }
    }

    // Step 7: the turn counter.
    state.turn += 1;
    if (state.turn >= rules.turn_limit) return Result::GhostWins;
    return Result::Running;
}

State new_game(const Rules& rules, Random& random) {
    State state{};                              // hunter in the Hall, all candles unlit
    state.ghost_room = 1 + random.below(3);
    state.courage    = rules.courage;
    state.film       = rules.film;
    state.last_creak = -1;
    return state;
}
