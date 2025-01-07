#include <iostream>

#include "game.hpp"

int main() {
    Rules rules;
    State state{};                  // {} sets everything to zero

    state.hunter_room = 0;          // the hunter starts in the Hall
    state.courage     = rules.courage;
    state.film        = rules.film;
    state.last_creak  = -1;         // silence, because 0 would mean the Hall

    std::cout << state.hunter_room << ' ' << state.courage << ' ' << state.film << '\n';
}
