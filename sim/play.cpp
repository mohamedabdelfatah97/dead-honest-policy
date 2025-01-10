#include <iostream>
#include <random>
#include <string>
#include <vector>

#include "bots.hpp"

const char* const room_names[4] = {"Hall", "Kitchen", "Study", "Library"};

// Asks until the player types a legal action. Returns -1 if the input ends.
int ask(const std::vector<int>& legal) {
    std::string line;
    while (true) {
        std::cout << "> " << std::flush;
        if (std::getline(std::cin, line).fail()) return -1;
        for (int action : legal) {
            if (line == std::to_string(action)) return action;
        }
        std::cout << "Please type one of the numbers above.\n";
    }
}

void print_status(const State& state) {
    std::cout << "\nTurn " << state.turn + 1 << "   Courage " << state.courage
              << "   Film " << state.film << "   Candles lit:";
    for (int room = 0; room < 4; ++room) {
        if (state.candle[room]) std::cout << ' ' << room_names[room];
    }
    std::cout << '\n';
}

// Never print the ghost's room here. Only a fright or a photo hit may give it away.
int ask_hunter(const State& state, const Rules& rules) {
    int here = state.hunter_room;
    print_status(state);
    std::cout << "You are in the " << room_names[here] << ".\n";
    if (state.last_creak == -1) std::cout << "Silence.\n";
    else std::cout << "*CREAK* from the " << room_names[state.last_creak] << ".\n";

    std::cout << "[0] wait  [1] " << room_names[here ^ 1] << "  [2] " << room_names[here ^ 2];
    if (hunter_can(state, 3, rules)) std::cout << "  [3] light candle";
    if (hunter_can(state, 4, rules)) std::cout << "  [4] photo";
    std::cout << '\n';

    std::vector<int> legal;
    for (int action = 0; action < 5; ++action) {
        if (hunter_can(state, action, rules)) legal.push_back(action);
    }
    return ask(legal);
}

int ask_ghost(const State& state, const Rules& rules) {
    print_status(state);
    std::cout << "The hunter is in the " << room_names[state.hunter_room] << ".\n";
    if (state.ghost_gone > 0) {
        std::cout << "You are gone. Turns until you return: " << state.ghost_gone << '\n';
        return 0;
    }
    int here = state.ghost_room;
    std::cout << "You are in the " << room_names[here] << ".\n";
    std::cout << "[0] stay silent  [1] " << room_names[here ^ 1] << "  [2] " << room_names[here ^ 2];

    std::vector<int> legal = {0, 1, 2};
    for (int action = 3; action < 7; ++action) {
        if (ghost_can(state, action, rules)) {
            legal.push_back(action);
            std::cout << "  [" << action << "] fake " << room_names[action - 3];
        }
    }
    std::cout << '\n';
    return ask(legal);
}

int main(int argc, char** argv) {
    std::string side = argc > 1 ? argv[1] : "";
    if (side != "hunter" && side != "ghost") {
        std::cout << "Usage: ./build/play hunter   or   ./build/play ghost\n";
        return 1;
    }
    bool   you_hunt = side == "hunter";
    Rules  rules;
    Random random(std::random_device{}());            // a different game every time
    State  state = new_game(rules, random);
    Memory memory;
    Result result = Result::Running;
    std::vector<std::string> creaks;                  // shown after the game

    while (result == Result::Running) {
        // The ghost's half.
        int ghost_action = you_hunt ? ghost_faker(state, rules, random) : ask_ghost(state, rules);
        if (ghost_action == -1) return 0;
        ghost_acts(state, ghost_action, rules, random);
        if (state.last_creak != -1) {
            creaks.push_back("Turn " + std::to_string(state.turn + 1) + ": " +
                             room_names[state.last_creak] + (ghost_action >= 3 ? ", fake" : ", real"));
        }
        if (you_hunt == false) {
            if (state.last_creak == -1) std::cout << "The hunter hears nothing.\n";
            else std::cout << "The hunter hears a creak in the " << room_names[state.last_creak] << ".\n";
        }

        // The hunter's half.
        int hunter_action = you_hunt ? ask_hunter(state, rules)
                                     : hunter_listener(state, rules, random, memory);
        if (hunter_action == -1) return 0;
        result = hunter_acts(state, hunter_action, rules, random);

        // What happened.
        std::string who = you_hunt ? "You" : "The hunter";
        if (hunter_action == 0) std::cout << who << " waited.\n";
        if (hunter_action == 1 || hunter_action == 2) {
            std::cout << who << " went to the " << room_names[state.hunter_room] << ".\n";
        }
        if (hunter_action == 3) std::cout << who << " lit the candle.\n";
        if (hunter_action == 4) {
            std::cout << who << " took a photo: " << (state.photo_hit ? "HIT, the ghost is gone for 3 turns.\n"
                                                                      : "nothing there.\n");
        }
        if (state.frightened) std::cout << "BOO. The ghost is here. Courage is now " << state.courage << ".\n";
    }

    std::cout << (result == Result::HunterWins ? "\nThe hunter wins.\n" : "\nThe ghost wins.\n");
    std::cout << "Creaks in this game:\n";
    for (const std::string& creak : creaks) std::cout << "  " << creak << '\n';
}
