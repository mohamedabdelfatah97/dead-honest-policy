#include <iostream>

#include "game.hpp"

// How many of the hunter's five actions are allowed right now?
int count_hunter_actions(const State& state, const Rules& rules) {
    int count = 0;
    for (int action = 0; action < 5; ++action) {
        if (hunter_can(state, action, rules)) ++count;
    }
    return count;
}

// How many of the ghost's seven actions are allowed right now?
int count_ghost_actions(const State& state, const Rules& rules) {
    int count = 0;
    for (int action = 0; action < 7; ++action) {
        if (ghost_can(state, action, rules)) ++count;
    }
    return count;
}

int main() {
    Rules rules;
    State state{};                  // {} sets everything to zero

    state.hunter_room = 0;          // the hunter starts in the Hall
    state.ghost_room  = 3;          // the Library, fixed until we add randomness
    state.courage     = rules.courage;
    state.film        = rules.film;
    state.last_creak  = -1;         // silence, because 0 would mean the Hall

    std::cout << "hunter at the start: " << count_hunter_actions(state, rules) << " (expect 5)\n";
    std::cout << "ghost at the start:  " << count_ghost_actions(state, rules) << " (expect 6)\n";

    State used_up = state;
    used_up.candle[0] = true;       // the Hall candle is lit
    used_up.film      = 0;          // and the film is used up
    std::cout << "candle lit, no film: " << count_hunter_actions(used_up, rules) << " (expect 3)\n";

    State gone = state;
    gone.ghost_gone = 3;
    std::cout << "ghost gone:          " << count_ghost_actions(gone, rules) << " (expect 1)\n";

    Rules honest = rules;
    honest.ghost_can_fake = false;
    std::cout << "faking turned off:   " << count_ghost_actions(state, honest) << " (expect 3)\n";
}
