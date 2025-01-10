#pragma once

#include "game.hpp"

// What each agent sees, as a list of numbers for its network.
const int hunter_view_size = 24;
const int ghost_view_size  = 28;

// The 24 numbers both lists start with. The ghost's room must never be used here.
inline void shared_view(const State& state, int creak, const Rules& rules, float* out) {
    for (int i = 0; i < 24; ++i) out[i] = 0.0f;

    out[state.hunter_room] = 1.0f;                                          // 0 to 3
    for (int room = 0; room < 4; ++room) out[4 + room] = state.candle[room];   // 4 to 7
    out[8]  = float(state.courage)    / rules.courage;
    out[9]  = float(state.film)       / rules.film;
    out[10] = float(state.ghost_gone) / rules.gone_turns;
    out[11] = float(state.turn)       / rules.turn_limit;
    out[12] = state.frightened;
    out[13] = state.photo_hit;
    out[14 + state.hunter_last] = 1.0f;                                     // 14 to 18
    out[19 + creak + 1] = 1.0f;                                             // 19 silence, 20 to 23 rooms
}

// Make this list after the ghost acts, so it holds this turn's creak.
inline void hunter_view(const State& state, const Rules& rules, float* out) {
    int creak = rules.hunter_can_hear ? state.last_creak : -1;
    shared_view(state, creak, rules, out);
}

// Make this list before the ghost acts, so it holds last turn's creak.
inline void ghost_view(const State& state, const Rules& rules, float* out) {
    shared_view(state, state.last_creak, rules, out);
    for (int room = 0; room < 4; ++room) out[24 + room] = state.ghost_room == room;   // 24 to 27
}
