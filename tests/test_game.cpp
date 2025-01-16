#include <iostream>
#include <vector>

#include "../sim/bots.hpp"
#include "../sim/views.hpp"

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

// Test 8: after a hit on turn 3, the ghost is gone for turns 4, 5 and 6.
void test_ghost_absence() {
    Rules rules;
    Random random(1);
    State state = start(0);
    state.turn = 2;                             // two turns played, so this is turn 3
    hunter_acts(state, 4, rules, random);

    for (int turn = 4; turn <= 6; ++turn) {
        CHECK(state.ghost_gone > 0);
        CHECK(ghost_can(state, 0, rules));
        for (int action = 1; action < 7; ++action) {
            CHECK(ghost_can(state, action, rules) == false);
        }
        ghost_acts(state, 0, rules, random);
        hunter_acts(state, 0, rules, random);
    }
    CHECK(state.ghost_gone == 0);               // back before turn 7
}

// Test 9: the ghost never returns to the hunter's room. The others are equally likely.
void test_ghost_return() {
    Rules rules;
    Random random(1);
    int returns[4] = {0, 0, 0, 0};
    for (int i = 0; i < 10000; ++i) {
        State state = start(0);
        state.hunter_room = 2;
        state.ghost_gone  = 1;                  // it comes back at the end of this turn
        hunter_acts(state, 0, rules, random);
        returns[state.ghost_room] += 1;
    }
    std::cout << "returns to rooms 0 to 3: " << returns[0] << ' ' << returns[1] << ' '
              << returns[2] << ' ' << returns[3] << '\n';
    CHECK(returns[2] == 0);
    for (int room : {0, 1, 3}) CHECK(returns[room] > 3130 && returns[room] < 3530);
}

// Test 12: 20 turns without a winner, and the ghost wins.
void test_turn_limit() {
    Rules rules;
    Random random(1);
    State state = start(3);
    for (int turn = 1; turn <= 19; ++turn) {
        CHECK(hunter_acts(state, 0, rules, random) == Result::Running);
    }
    CHECK(hunter_acts(state, 0, rules, random) == Result::GhostWins);
    CHECK(state.turn == 20);
}

// Plays one game with random legal actions and writes down everything that happens.
std::vector<int> play_random_game(int seed) {
    Rules rules;
    Random random(seed);
    State state = new_game(rules, random);
    std::vector<int> log = {state.ghost_room};
    Result result = Result::Running;

    while (result == Result::Running) {
        int ghost_action = random.below(7);
        while (ghost_can(state, ghost_action, rules) == false) ghost_action = random.below(7);
        ghost_acts(state, ghost_action, rules, random);

        int hunter_action = random.below(5);
        while (hunter_can(state, hunter_action, rules) == false) hunter_action = random.below(5);
        result = hunter_acts(state, hunter_action, rules, random);

        for (int value : {ghost_action, state.last_creak, hunter_action, state.ghost_room,
                          state.hunter_room, state.courage, state.film, state.ghost_gone}) {
            log.push_back(value);
        }
    }
    log.push_back(static_cast<int>(result));
    return log;
}

// Test 13: the same seed gives the same game, and other seeds give other games.
void test_same_seed() {
    for (int seed = 0; seed < 100; ++seed) {
        CHECK(play_random_game(seed) == play_random_game(seed));
    }
    CHECK(play_random_game(1) != play_random_game(2));
}

// Test 14: the example game in docs/rules.md, row by row.
void test_example_game() {
    struct Row { int ghost, creak, hunter, courage, film, candles; };
    const Row rows[8] = {
        {2,  1, 3, 3, 3, 1},                    // hunter lights the Hall
        {0, -1, 1, 2, 3, 1},                    // walks into the ghost: fright
        {0, -1, 4, 2, 2, 1},                    // photo: hit
        {0, -1, 3, 2, 2, 2},                    // lights the Kitchen
        {0, -1, 2, 2, 2, 2},                    // moves to the Library
        {0, -1, 3, 2, 2, 3},                    // lights the Library
        {5,  2, 1, 2, 2, 3},                    // the ghost fakes a creak in the Study
        {2,  2, 3, 2, 2, 4},                    // the ghost really comes, but the hunter wins
    };
    Rules rules;
    rules.creak_chance = 1.0;                   // in the example, every move creaks
    Random random(1);
    State state = start(3);

    for (int i = 0; i < 8; ++i) {
        const Row& row = rows[i];
        ghost_acts(state, row.ghost, rules, random);
        CHECK(state.last_creak == row.creak);

        Result result = hunter_acts(state, row.hunter, rules, random);
        int candles = state.candle[0] + state.candle[1] + state.candle[2] + state.candle[3];
        CHECK(state.courage == row.courage);
        CHECK(state.film == row.film);
        CHECK(candles == row.candles);
        CHECK(state.frightened == (i == 1));
        CHECK(state.photo_hit == (i == 2));
        CHECK(result == (i == 7 ? Result::HunterWins : Result::Running));

        if (i == 5) {
            CHECK(state.ghost_gone == 0);
            state.ghost_room = 0;               // in the example, it returns to the Hall
        }
    }
}

int count_hunter_actions(const State& state, const Rules& rules) {
    int count = 0;
    for (int action = 0; action < 5; ++action) count += hunter_can(state, action, rules);
    return count;
}

int count_ghost_actions(const State& state, const Rules& rules) {
    int count = 0;
    for (int action = 0; action < 7; ++action) count += ghost_can(state, action, rules);
    return count;
}

// Step 1.2: how many actions are legal. These checks used to be in main.cpp.
void test_legal_actions() {
    Rules rules;
    State state = start(3);
    CHECK(count_hunter_actions(state, rules) == 5);
    CHECK(count_ghost_actions(state, rules) == 6);

    State used_up = state;
    used_up.candle[0] = true;
    used_up.film      = 0;
    CHECK(count_hunter_actions(used_up, rules) == 3);

    State gone = state;
    gone.ghost_gone = 3;
    CHECK(count_ghost_actions(gone, rules) == 1);

    Rules honest = rules;
    honest.ghost_can_fake = false;
    CHECK(count_ghost_actions(state, honest) == 3);
}

std::vector<float> see_as_hunter(const State& state, const Rules& rules) {
    std::vector<float> view(hunter_view_size);
    hunter_view(state, rules, view.data());
    return view;
}

std::vector<float> see_as_ghost(const State& state, const Rules& rules) {
    std::vector<float> view(ghost_view_size);
    ghost_view(state, rules, view.data());
    return view;
}

// The most important test: the ghost's room must never change what the hunter sees.
void test_no_leak() {
    Rules rules;
    Random random(1);
    Memory memory;
    int checked = 0;
    for (int game = 0; game < 1000; ++game) {
        State state = new_game(rules, random);
        Result result = Result::Running;
        while (result == Result::Running) {
            ghost_acts(state, ghost_random(state, rules, random), rules, random);
            for (int room = 0; room < 4; ++room) {
                State other = state;
                other.ghost_room = room;
                CHECK(see_as_hunter(other, rules) == see_as_hunter(state, rules));
                CHECK((see_as_ghost(other, rules) == see_as_ghost(state, rules)) == (room == state.ghost_room));
                ++checked;
            }
            result = hunter_acts(state, hunter_random(state, rules, random, memory), rules, random);
        }
    }
    std::cout << "leak checks: " << checked << '\n';
}

// A real creak and a fake one in the same room must look the same to the hunter.
void test_fake_looks_real() {
    Rules rules;
    rules.creak_chance = 1.0;
    Random random(1);
    State real = start(1);
    ghost_acts(real, 2, rules, random);         // really moves from the Kitchen to the Library
    State fake = start(1);
    ghost_acts(fake, 6, rules, random);         // stays in the Kitchen, fakes the Library
    CHECK(real.ghost_room == 3 && fake.ghost_room == 1);
    CHECK(see_as_hunter(real, rules) == see_as_hunter(fake, rules));
}

// With fakes_are_heard off, a fake is the same as staying silent, for both players.
void test_silent_fake() {
    Rules rules;
    rules.fakes_are_heard = false;
    Random random(1);
    for (int room = 0; room < 3; ++room) {
        State fake = start(3);
        CHECK(ghost_can(fake, 3 + room, rules));    // the button still works
        ghost_acts(fake, 3 + room, rules, random);
        State silent = start(3);
        ghost_acts(silent, 0, rules, random);
        CHECK(fake.ghost_room == 3);
        CHECK(fake.last_creak == -1);
        CHECK(see_as_hunter(fake, rules) == see_as_hunter(silent, rules));
        CHECK(see_as_ghost(fake, rules) == see_as_ghost(silent, rules));
    }
}

// Every number sits in the right place.
void test_view_values() {
    Rules rules;
    State state = start(3);
    state.hunter_room = 1;
    state.candle[0]   = true;
    state.courage     = 2;
    state.film        = 1;
    state.ghost_gone  = 3;
    state.turn        = 5;
    state.last_creak  = 2;
    state.hunter_last = 4;
    state.photo_hit   = true;
    std::vector<float> expected = {
        0, 1, 0, 0,                             // hunter in the Kitchen
        1, 0, 0, 0,                             // the Hall candle is lit
        2 / 3.0f, 1 / 3.0f, 1, 0.25f,           // courage, film, ghost gone, turn
        0, 1,                                   // not frightened, photo hit
        0, 0, 0, 0, 1,                          // last action: photo
        0, 0, 0, 1, 0,                          // creak in the Study
    };
    CHECK(see_as_hunter(state, rules) == expected);

    std::vector<float> ghost_expected = expected;
    ghost_expected.insert(ghost_expected.end(), {0, 0, 0, 1});   // ghost's room: Library
    CHECK(see_as_ghost(state, rules) == ghost_expected);

    // A deaf hunter always gets "silence", but the ghost still knows.
    Rules deaf = rules;
    deaf.hunter_can_hear = false;
    expected[19] = 1;
    expected[22] = 0;
    CHECK(see_as_hunter(state, deaf) == expected);
    CHECK(see_as_ghost(state, deaf) == ghost_expected);
}

int main() {
    test_legal_actions();
    test_ghost_move();
    test_ghost_fake();
    test_ghost_silent();
    test_hunter_move();
    test_last_candle();
    test_other_candle();
    test_walk_into_ghost();
    test_photo();
    test_third_fright();
    test_ghost_absence();
    test_ghost_return();
    test_turn_limit();
    test_same_seed();
    test_example_game();
    test_no_leak();
    test_fake_looks_real();
    test_silent_fake();
    test_view_values();

    if (failed == 0) std::cout << "all tests passed\n";
    return failed == 0 ? 0 : 1;
}
