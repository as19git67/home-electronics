# GPS-Dienst des Minimo für den Raspberry Pi.
#
# Beim OpenMower-v2-Mainboard liefert die Firmware den GpsService (Dienst-ID 6).
# Beim Minimo hängt der ZED-F9P am Pi, deshalb läuft dieser Dienst hier als
# Linux-Prozess mit dem Linux-Port von libxbot-service. mower_comms_v2 findet
# ihn per Multicast wie jeden anderen Dienst.
#
#   cmake -S . -B build && cmake --build build -j && ctest --test-dir build
cmake_minimum_required(VERSION 3.22)
project(minimo_gps_service C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(CMAKE_VERSION VERSION_GREATER_EQUAL "3.24.0")
  cmake_policy(SET CMP0135 NEW)
endif()

include(cmake/xbot.cmake)

# UBX-Auswertung ohne Abhängigkeiten, für Dienst und Tests
add_library(ubx STATIC src/ubx.cpp)
target_include_directories(ubx PUBLIC src)
target_compile_options(ubx PRIVATE -Wall -Wextra -Werror)

add_executable(minimo-gps-service src/main.cpp src/gps_service.cpp src/port.cpp)
target_add_service(minimo-gps-service GpsService ${OM_SERVICES}/gps_service.json)
target_link_libraries(minimo-gps-service PRIVATE ubx xbot-service)
target_compile_options(minimo-gps-service PRIVATE -Wall -Wextra)
install(TARGETS minimo-gps-service)

enable_testing()
add_executable(test_ubx test/test_ubx.cpp)
target_link_libraries(test_ubx PRIVATE ubx)
add_test(NAME ubx COMMAND test_ubx)
