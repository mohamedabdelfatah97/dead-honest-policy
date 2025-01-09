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

// A game at the start, with the ghost in the room we choose.
State start(int ghost_room) {
    Rules rules;
    State state{};
    state.ghost_room = ghost_room;
    state.courage    = rules.courage;
    state.film       = rules.film;
    state.last_creak = -1;
    return state;
}

// Test 1: moving horizontally twice brings the hunter back.
void test_hunter_move() {
    Rules rules;
    Random random(1);
    State state = start(3);
    hunter_acts(state, 1, rules, random);
    CHECK(state.hunter_room == 1);
    hunter_acts(state, 1, rules, random);
    CHECK(state.hunter_room == 0);
    CHECK(state.turn == 2);
}

// Test 2: the last candle wins, even with the ghost in the room.
void test_last_candle() {
    Rules rules;
    Random random(1);
    State state = start(0);
    state.candle[1] = state.candle[2] = state.candle[3] = true;
    CHECK(hunter_acts(state, 3, rules, random) == Result::HunterWins);
    CHECK(state.courage == 3);
}

// Test 3: another candle gets lit, but the ghost still frightens.
void test_other_candle() {
    Rules rules;
    Random random(1);
    State state = start(0);
    CHECK(hunter_acts(state, 3, rules, random) == Result::Running);
    CHECK(state.candle[0]);
    CHECK(state.courage == 2);
}

// Test 4: walking into the ghost's room costs courage.
void test_walk_into_ghost() {
    Rules rules;
    Random random(1);
    State state = start(1);
    hunter_acts(state, 1, rules, random);
    CHECK(state.courage == 2);
    CHECK(state.frightened);
}

// Tests 5 and 6: a photo hits only if the ghost is here. Both use film.
void test_photo() {
    Rules rules;
    Random random(1);
    State hit = start(0);
    hunter_acts(hit, 4, rules, random);
    CHECK(hit.photo_hit);
    CHECK(hit.film == 2);
    CHECK(hit.courage == 3);
    CHECK(hit.ghost_gone == 3);

    State miss = start(3);
    hunter_acts(miss, 4, rules, random);
    CHECK(miss.photo_hit == false);
    CHECK(miss.film == 2);
    CHECK(miss.ghost_gone == 0);
}

// Test 7: the third fright ends the game.
void test_third_fright() {
    Rules rules;
    Random random(1);
    State state = start(0);
    CHECK(hunter_acts(state, 0, rules, random) == Result::Running);
    CHECK(hunter_acts(state, 0, rules, random) == Result::Running);
    CHECK(hunter_acts(state, 0, rules, random) == Result::GhostWins);
    CHECK(state.courage == 0);
}

int main() {
    test_ghost_move();
    test_ghost_fake();
    test_ghost_silent();
    test_hunter_move();
    test_last_candle();
    test_other_candle();
    test_walk_into_ghost();
    test_photo();
    test_third_fright();

    if (failed == 0) std::cout << "all tests passed\n";
    return failed == 0 ? 0 : 1;
}
