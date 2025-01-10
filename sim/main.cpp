#include <cmath>
#include <cstdio>

#include "bots.hpp"

using GhostBot  = int (*)(const State&, const Rules&, Random&);
using HunterBot = int (*)(const State&, const Rules&, Random&, Memory&);

// One pairing, with the reference numbers from the plan.
struct Pairing {
    const char* hunter_name;
    HunterBot   hunter;
    const char* ghost_name;
    GhostBot    ghost;
    double      expected_wins;
    double      expected_turns;
};

const Pairing pairings[] = {
    {"Random",   hunter_random,   "Random",       ghost_random, 0.040, 14.46},
    {"Random",   hunter_random,   "Honest",       ghost_honest, 0.039, 14.35},
    {"Random",   hunter_random,   "Chaser",       ghost_chaser, 0.015, 11.58},
    {"Random",   hunter_random,   "Camper",       ghost_camper, 0.033, 14.45},
    {"Random",   hunter_random,   "Chaser+fakes", ghost_faker,  0.023, 12.15},
    {"Lighter",  hunter_lighter,  "Random",       ghost_random, 0.868,  6.72},
    {"Lighter",  hunter_lighter,  "Honest",       ghost_honest, 0.826,  6.63},
    {"Lighter",  hunter_lighter,  "Chaser",       ghost_chaser, 0.332,  5.66},
    {"Lighter",  hunter_lighter,  "Camper",       ghost_camper, 1.000,  7.00},
    {"Lighter",  hunter_lighter,  "Chaser+fakes", ghost_faker,  0.700,  6.40},
    {"Listener", hunter_listener, "Random",       ghost_random, 0.918,  8.37},
    {"Listener", hunter_listener, "Honest",       ghost_honest, 0.957,  7.85},
    {"Listener", hunter_listener, "Chaser",       ghost_chaser, 0.995,  9.04},
    {"Listener", hunter_listener, "Camper",       ghost_camper, 1.000,  7.00},
    {"Listener", hunter_listener, "Chaser+fakes", ghost_faker,  0.989,  9.03},
};

int main() {
    const int games = 100000;
    Rules rules;
    int wrong = 0;

    std::printf("%-9s %-13s %6s %6s %7s %7s\n", "Hunter", "Ghost", "wins", "plan", "turns", "plan");
    for (const Pairing& pair : pairings) {
        Random random(1);
        int wins  = 0;
        int turns = 0;

        for (int game = 0; game < games; ++game) {
            State  state  = new_game(rules, random);
            Memory memory;
            Result result = Result::Running;
            while (result == Result::Running) {
                ghost_acts(state, pair.ghost(state, rules, random), rules, random);
                result = hunter_acts(state, pair.hunter(state, rules, random, memory), rules, random);
                ++turns;
            }
            if (result == Result::HunterWins) ++wins;
        }

        double win_rate = double(wins) / games;
        bool   ok       = std::abs(win_rate - pair.expected_wins) <= 0.005;
        if (ok == false) ++wrong;
        std::printf("%-9s %-13s %6.3f %6.3f %7.2f %7.2f  %s\n", pair.hunter_name, pair.ghost_name,
                    win_rate, pair.expected_wins, double(turns) / games, pair.expected_turns,
                    ok ? "ok" : "WRONG");
    }
    std::printf("%d of 15 pairings are wrong\n", wrong);
    return wrong == 0 ? 0 : 1;
}
