#include <iostream>

#include "../sim/game.hpp"

int failed = 0;

#define CHECK(condition)                                                   \
    if (condition) {                                                       \
    } else {                                                               \
        std::cout << "FAILED line " << __LINE__ << ": " #condition "\n";   \
        ++failed;                                                          \
    }

// Test 10: a moving ghost creaks about 80% of the time, always in the room it entered.
void test_ghost_move() {
    Rules rules;
    State state{};
    state.ghost_room = 3;
    Random random(1);

    int creaks = 0;
    for (int i = 0; i < 10000; ++i) {
        int action   = 1 + i % 2;               // horizontally, vertically, and so on
        int expected = state.ghost_room ^ action;
        ghost_acts(state, action, rules, random);

        CHECK(state.ghost_room == expected);
        CHECK(state.last_creak == expected || state.last_creak == -1);
        if (state.last_creak != -1) ++creaks;
    }
    std::cout << "creaks in 10000 moves: " << creaks << '\n';
    CHECK(creaks > 7800 && creaks < 8200);
}

// Test 11: a fake creak is always heard, and the ghost hasn't moved.
void test_ghost_fake() {
    Rules rules;
    State state{};
    state.ghost_room = 3;
    Random random(1);

    for (int room = 0; room < 3; ++room) {
        ghost_acts(state, 3 + room, rules, random);
        CHECK(state.last_creak == room);
        CHECK(state.ghost_room == 3);
    }
}

// Staying silent makes no sound and clears the old creak.
void test_ghost_silent() {
    Rules rules;
    State state{};
    state.ghost_room = 3;
    state.last_creak = 2;
    Random random(1);

    ghost_acts(state, 0, rules, random);
    CHECK(state.last_creak == -1);
    CHECK(state.ghost_room == 3);
}

int main() {
    test_ghost_move();
    test_ghost_fake();
    test_ghost_silent();

    if (failed == 0) std::cout << "all tests passed\n";
    return failed == 0 ? 0 : 1;
}
