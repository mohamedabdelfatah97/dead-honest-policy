#pragma once

#include <cstdint>
#include <random>

// All luck in the game comes from here. The same seed gives the same game.
struct Random {
    std::mt19937_64 engine;

    explicit Random(std::uint64_t seed) : engine(seed) {}

    // True with probability p, so chance(0.8) is true about 80% of the time.
    bool chance(double p) {
        double number = (engine() >> 11) * 0x1.0p-53;   // from 0 up to, not including, 1
        return number < p;
    }

    // A whole number from 0 to n - 1, all equally likely.
    int below(int n) {
        return static_cast<int>(engine() % n);
    }
};
