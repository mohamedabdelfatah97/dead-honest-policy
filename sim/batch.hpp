#pragma once

#include <cstdint>
#include <stdexcept>
#include <vector>

#include "views.hpp"

// Many games side by side. A finished game sits still until everything is reset.
class Batch {
public:
    Batch(int size, const Rules& rules) : rules(rules), random(0), states(size), finished(size) {
        reset(0);
    }

    int size() const { return static_cast<int>(states.size()); }

    // Starts all games again. The same seed gives the same games.
    void reset(std::uint64_t seed) {
        random = Random(seed);
        for (int i = 0; i < size(); ++i) {
            states[i]   = new_game(rules, random);
            finished[i] = false;
        }
    }

    // The lists of numbers for the networks, one row per game.
    void write_ghost_views(float* out) const {
        for (int i = 0; i < size(); ++i) ghost_view(states[i], rules, out + i * ghost_view_size);
    }
    void write_hunter_views(float* out) const {
        for (int i = 0; i < size(); ++i) hunter_view(states[i], rules, out + i * hunter_view_size);
    }

    // Which actions are allowed, one row per game.
    void write_ghost_legal(bool* out) const {
        for (int i = 0; i < size(); ++i) {
            for (int action = 0; action < 7; ++action) out[i * 7 + action] = ghost_can(states[i], action, rules);
        }
    }
    void write_hunter_legal(bool* out) const {
        for (int i = 0; i < size(); ++i) {
            for (int action = 0; action < 5; ++action) out[i * 5 + action] = hunter_can(states[i], action, rules);
        }
    }

    // The ghost's half of a turn in every running game.
    void act_ghosts(const int* actions) {
        for (int i = 0; i < size(); ++i) {
            if (finished[i]) continue;
            if (ghost_can(states[i], actions[i], rules) == false) throw std::invalid_argument("illegal ghost action");
            ghost_acts(states[i], actions[i], rules, random);
        }
    }

    // The hunter's half. Reward for the hunter: +1 win, -1 loss, otherwise 0.
    // The ghost's reward is the opposite.
    void act_hunters(const int* actions, float* reward, bool* done) {
        for (int i = 0; i < size(); ++i) {
            reward[i] = 0.0f;
            if (finished[i] == false) {
                if (hunter_can(states[i], actions[i], rules) == false) throw std::invalid_argument("illegal hunter action");
                Result result = hunter_acts(states[i], actions[i], rules, random);
                if (result == Result::HunterWins) reward[i] = 1.0f;
                if (result == Result::GhostWins) reward[i] = -1.0f;
                finished[i] = result != Result::Running;
            }
            done[i] = finished[i];
        }
    }

private:
    Rules              rules;
    Random             random;
    std::vector<State> states;
    std::vector<char>  finished;
};
