# Tests der hardwareunabhängigen Logik, laufen auf dem PC:
#   cmake -S test -B build-test && cmake --build build-test && ctest --test-dir build-test
cmake_minimum_required(VERSION 3.22)
project(minimo_firmware_tests CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
enable_testing()

add_executable(test_power test_power.cpp)
target_include_directories(test_power PRIVATE ../include)
target_compile_options(test_power PRIVATE -Wall -Wextra -Werror)
add_test(NAME power COMMAND test_power)

add_executable(test_emergency test_emergency.cpp)
target_include_directories(test_emergency PRIVATE ../include)
target_compile_options(test_emergency PRIVATE -Wall -Wextra -Werror)
add_test(NAME emergency COMMAND test_emergency)

add_executable(test_motor test_motor.cpp)
target_include_directories(test_motor PRIVATE ../include)
target_compile_options(test_motor PRIVATE -Wall -Wextra -Werror)
add_test(NAME motor COMMAND test_motor)

add_executable(test_charge test_charge.cpp)
target_include_directories(test_charge PRIVATE ../include)
target_compile_options(test_charge PRIVATE -Wall -Wextra -Werror)
add_test(NAME charge COMMAND test_charge)

add_executable(test_sound test_sound.cpp)
target_include_directories(test_sound PRIVATE ../include)
target_compile_options(test_sound PRIVATE -Wall -Wextra -Werror)
add_test(NAME sound COMMAND test_sound)

add_executable(test_keypad test_keypad.cpp)
target_include_directories(test_keypad PRIVATE ../include)
target_compile_options(test_keypad PRIVATE -Wall -Wextra -Werror)
add_test(NAME keypad COMMAND test_keypad)
