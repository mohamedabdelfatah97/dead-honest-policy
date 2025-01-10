cmake_minimum_required(VERSION 3.20)
project(dead_honest_policy LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Debug unless asked otherwise, so assert() stops the program on mistakes.
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Debug)
endif()

add_compile_options(-Wall -Wextra -Wpedantic)

add_executable(ghost sim/main.cpp sim/game.cpp)
add_executable(tests tests/test_game.cpp sim/game.cpp)
add_executable(play sim/play.cpp sim/game.cpp)
